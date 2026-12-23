---
name: player-avatar
description: "The live player in a Decentraland scene. Use when the user wants to read player position or profile, fetch avatar appearance for off-scene addresses (parcel owners, NFT holders), dress the player in scene wearables (a costume, uniform or outfit from .glb files in the scene, or catalog items) or change their skin, hair or eye color or body shape while in the scene, read equipped wearables and which ones are visible, trigger emotes, seat the player on a chair or bench, attach items to players/avatar (cosmetic vs held gameplay items), show a custom label plate above a player's or NPC's nametag (AvatarNametag), hide avatars or disable passports in zones (AvatarModifierArea), adjust locomotion speed, teleport the player (movePlayerTo), or listen for scene entry/exit. Do NOT use for NPC characters (see npcs), modeling a wearable GLB (see wearables), wallet/blockchain checks (see nft-blockchain), freezing player movement (see advanced-input for InputModifier), or camera mode (see camera-control)."
---

# Player and Avatar System in Decentraland

## CRITICAL: The player Transform is READ-ONLY from scene code

`Transform` on `engine.PlayerEntity` is engine-controlled. **Mutations from scene code are silently ignored** — your code compiles, runs, no error is thrown, and nothing moves in-world. This is the most common bug when trying to lift, push, knock back, float, or teleport the player.

```typescript
// WRONG — compiles cleanly, runs, does NOTHING in-world
const t = Transform.getMutable(engine.PlayerEntity)
t.position.y += 0.1                      // ignored
t.position = Vector3.create(8, 0, 8)     // ignored
Transform.createOrReplace(engine.PlayerEntity, { ... }) // ignored
```

**Symptom to recognize:** TypeScript accepts the code, the system ticks, no console error, but the avatar never moves. If you wrote `Transform...PlayerEntity` and expected motion, this is your bug.

**Correct API by intent:**

| Goal | Use | Skill |
|------|-----|-------|
| Instant teleport / smooth slide to a point | `movePlayerTo` from `~system/RestrictedActions` | this skill, see below |
| Lift / float / launch / jump pad / knockback / push / wind / repulsion | `Physics.*` from `@dcl/sdk/ecs` | `player-physics` |
| Restrict / freeze movement | `InputModifier` on `engine.PlayerEntity` | `advanced-input` |
| Change run speed / jump height | `AvatarLocomotionSettings` on `engine.PlayerEntity` | this skill, see below |

`Transform.get(engine.PlayerEntity)` is valid for **reading** position and rotation only. Its `position` is the avatar root, at the feet.

## Player Position and Movement (Reading)

Access the player's position via the reserved `engine.PlayerEntity`:

```typescript
import { engine, Transform } from '@dcl/sdk/ecs'

function trackPlayer() {
	if (!Transform.has(engine.PlayerEntity)) return

	const playerTransform = Transform.get(engine.PlayerEntity)
	console.log('Player position:', playerTransform.position)
	console.log('Player rotation:', playerTransform.rotation)
}

engine.addSystem(trackPlayer)
```

Always check `Transform.has(engine.PlayerEntity)` before reading player data — it may not be ready on the first frame.

### Player speed — average over a window, never per frame

**The player `Transform` does not advance every scene tick.** A per-frame speed computed as `Vector3.distance(pos, lastPos) / dt` therefore alternates between `0` on ticks with no update and roughly `2x` the real speed on the next one, and any "speed above X held for N seconds" test never passes. Observed in-world (SDK 7.30.1, 2026-10-12): a ~9 m/s sprint never satisfied a per-frame `speed > 7.5` held 0.5 s; the same threshold over 0.5 s windows triggered on the first try.

Accumulate instead, and reset the window when it closes:

```typescript
let winDist = 0, winTime = 0
let last = Vector3.Zero()

function speedSystem(dt: number) {
	if (!Transform.has(engine.PlayerEntity)) return
	const pos = Transform.get(engine.PlayerEntity).position
	const step = Vector3.distance(pos, last)
	last = pos
	if (step > 3) return          // teleport / respawn — discard, don't accumulate
	winDist += step
	winTime += dt
	if (winTime < 0.5) return     // window must be >= ~0.5 s to be stable
	const speed = winDist / winTime
	winDist = 0; winTime = 0
	// ... compare `speed` against your threshold here
}
```

Skip any single delta over ~3 m: that is a teleport or a respawn, not movement, and it spikes the average.

### Distance-Based Logic

```typescript
import { Vector3 } from '@dcl/sdk/math'

function proximityCheck() {
	const playerPos = Transform.get(engine.PlayerEntity).position
	const npcPos = Transform.get(npcEntity).position
	const distance = Vector3.distance(playerPos, npcPos)

	if (distance < 5) {
		console.log('Player is near the NPC')
	}
}

engine.addSystem(proximityCheck)
```

### Remote players' positions are scene-relative

Another player's `Transform` (entities from `engine.getEntitiesWith(PlayerIdentityData)`), `getPlayer({ userId }).position`, `onEnterScene` and items attached to other players are **scene-relative**: the same frame as `Transform.get(engine.PlayerEntity)`, on desktop and on mobile. `getPlayer` returns the same frame.

Derive anything safety-critical from the local player's own position on each client, not from a remote one.

## Player Profile Data

Get the player's name, wallet address, and guest status. `player.wearables` and `player.emotes` are copies of the profile, not the frozen component arrays, so mutating them changes nothing on the avatar (to change it, see *Dress the Player*):

```typescript
import { getPlayer } from '@dcl/sdk/src/players'

function main() {
	const player = getPlayer()
	if (player) {
		console.log('Name:', player.name)
		console.log('User ID:', player.userId)
		console.log('Is guest:', player.isGuest)
	}
}
```

- `userId` — the player's Ethereum wallet address (or guest ID)
- `isGuest` — `true` if the player hasn't connected a wallet

Check `isGuest` before attempting any wallet-dependent feature (guests have no on-chain identity).

Whether the player owns a claimed NAME is not on `getPlayer()`. `getUserData({})` (`~system/UserIdentity`) and `getPlayerData({ userId })` (`~system/Players`) return it as `data.hasClaimedName` (`@dcl/sdk` 7.36.0+, protocol `user_data.proto`), but only the Bevy web client fills it; the desktop client's responses have no such field (unity-explorer `UserIdentityApiWrapper.GetUserDataResponse`, `PlayersWrap.PlayersGetUserDataResponse`) and the mobile app does not set it (godot-explorer), so `undefined` means unknown, not "no NAME".

## Profile Data for Off-Scene Users (Catalyst)

`getPlayer(userId)` only returns data for users **currently connected to this scene**. For any other address (parcel owner, NFT holder, leaderboard entry, off-scene claimant), fetch from the catalyst:

```
GET https://peer.decentraland.org/lambdas/profile/<wallet-address>
```

- Always use `peer.decentraland.org` — it is the canonical catalyst regardless of realm/world. Worlds servers do NOT expose `/lambdas`, so do not blindly read `realmInfo.baseUrl`.
- Response shape: `json.avatars[0].avatar.{ bodyShape, wearables, eyes:{color}, hair:{color}, skin:{color} }` (NOT the `json[0].metadata.avatars...` shape from older docs).
- Unknown address returns `{ avatars: [], timestamp: 0 }` — handle the empty array.
- Colors come as `{ r, g, b, a }` floats in `[0,1]`. Build a `Color3` and pass it directly to `AvatarShape.skinColor` / `hairColor` / `eyeColor` — these fields take a raw `Color3`, NOT `{ color: Color3 }` (wrapping causes TS2322).

`AvatarShape.create({ id: address })` with only an `id` does NOT auto-fetch wearables — the avatar renders undressed unless you supply `bodyShape`, `wearables`, and the color fields explicitly.

**Which API to use:**

- Local or in-scene player → `getPlayer(userId)` (sync, includes wearables/emotes).
- Off-scene address → `fetchAvatarFromCatalyst(address)` (async HTTP).

For the full helper (`fetchAvatarFromCatalyst`), end-to-end usage example, and gotchas, see `{baseDir}/references/catalyst-profile-fetch.md`.

## Avatar Attachments

Attach 3D objects to a player's avatar:

```typescript
import {
	engine,
	Transform,
	GltfContainer,
	AvatarAttach,
	AvatarAnchorPointType,
} from '@dcl/sdk/ecs'

const hat = engine.addEntity()
GltfContainer.create(hat, { src: 'assets/Models/hat.glb' })
Transform.create(hat, {})

// Attach to the local player's avatar
AvatarAttach.create(hat, {
	anchorPointId: AvatarAnchorPointType.AAPT_HEAD,
})
```

`AvatarAttach` requires the target player to be in the same scene — attachments disappear when the player leaves.

**The attached entity's own `Transform` position and rotation are ignored.** Every frame the Explorer sets that entity's world position and rotation to the anchor's. Only `scale` survives. It then writes the pose back into the entity's `Transform`, **relative to the local player**: `position` is the anchor's world position minus the player's (world axes, not rotated into the player's facing), and `rotation` is relative to the player's rotation. The offset is always from the **local** player, even when `avatarId` names another player (unity-explorer `AvatarAttachPlugin.cs` passes the local player's transform), so the written-back position of an item held by someone else is meaningless: use that player's own position. Removing `AvatarAttach` from a kept entity moves it far out of the scene (8000, 0, 0) until the scene writes its `Transform` again (unity-explorer `AvatarAttachHandlerSystem.HideDetached`): to drop a held item where it is, remove `AvatarAttach` in one tick and write its `Transform` in a later one (a write in the same tick is overwritten). The mobile app does not write the pose back (its `Transform` keeps what the scene wrote), so for gameplay (where a swing lands, where to spawn an effect) compute the point from the player's own `Transform` and facing rather than from the attached entity. Children keep their local Transforms, so to offset an attachment put the `AvatarAttach` on an empty root and parent the visible parts to it:

```typescript
import { Vector3 } from '@dcl/sdk/math'

const anchor = engine.addEntity()
Transform.create(anchor, {})
AvatarAttach.create(anchor, { anchorPointId: AvatarAnchorPointType.AAPT_HIP })

const padlock = engine.addEntity()
GltfContainer.create(padlock, { src: 'assets/Models/padlock.glb' })
Transform.create(padlock, { parent: anchor, position: Vector3.create(0.15, -0.1, 0.12) }) // offset from the hip
```

**Measure a seat offset; don't tune it by eye.** Eyeballed seat offsets took six owner corrections in one scene (2026-10). During `sittingChair` the hip sat about 0.37 m behind the avatar root and the seat offset that worked was 0.38 m, but those values come from one body and one emote. Measure your own: attach an empty entity to `AAPT_HIP` and play the sitting emote. Then read its `Transform` (`Transform.get` in scene code, or the Explorer MCP's `get_entity_details`, **unity-explorer-mcp**). By the write-back rule above, its `position` is the hip's offset from the player root in world axes, so turn it into the chair's frame using the player's facing. Then place the player root so the hip lands on the seat. The full sit-down sequence (lock, collider, move and face, emote, stand up on input): `{baseDir}/references/seating.md`.

### Held items vs cosmetic items — `AvatarAttach` vs parenting to `engine.CameraEntity` / `engine.PlayerEntity`

Three mechanisms make an entity follow the player. Pick by intent: *aim item*, *body-fixed item*, *hand prop* or *cosmetic*. Bone anchors carry the avatar's animation (idle bob, walk cycle, gestures), which suits cosmetics and makes anything aimed jitter. `engine.PlayerEntity` follows the root's position and body yaw only, so an item parented there stays level when the player looks up.

| Goal | Use | Tracks | Notes |
|------|-----|--------|-------|
| **Aim item** (the prop itself must point where the player looks): gun, aiming reticle, flashlight | `Transform.parent = engine.CameraEntity` plus a local offset in front of and below the camera | Camera yaw **+ pitch** | Points where the player looks, with no animation jitter. SDK6 `Attachable.FIRST_PERSON_CAMERA` maps here. |
| **Body-fixed item**: a non-aimed shield, a carried lantern, anything that should stay level | `Transform.parent = engine.PlayerEntity` plus a local offset | Root position + body **yaw only** | Wrong for guns: the muzzle stays flat when the player aims up. |
| **Hand prop**: a visible item in the hand that is thrown, handed over or shown to others (dart, ball, drink, a tool at rest) | `AvatarAttach` with `AAPT_RIGHT_HAND` / `AAPT_LEFT_HAND`; offset and rotation on a **child** entity (above) | The animated hand bone | Sits in the hand in every pose. Compute the aim or release point from the camera or the player root, never from the prop's `Transform` (the write-back differs on mobile, above). `engine.PlayerEntity` has no hand bone: a prop parented there floats beside the arm. |
| **Cosmetic**: hat, halo, backpack, name plate, glow, a torch other players see riding the avatar | `AvatarAttach` with an `anchorPointId` (`AAPT_HEAD`, `AAPT_SPINE`, `AAPT_LEFT_HAND`…) | The animated bone | Moves naturally with the body; never for aim (a gun on `AAPT_RIGHT_HAND` is unaimable). |

```typescript
import { engine, Transform, GltfContainer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const gun = engine.addEntity()
GltfContainer.create(gun, { src: 'assets/Models/blaster.glb' })
Transform.create(gun, {
	parent: engine.CameraEntity,               // yaw + pitch: aim tracks where the player looks
	position: Vector3.create(0.25, -0.2, 0.5), // right, down, forward of the camera
})
```

When equipping a held gun, force first person with `CameraModeArea` or a camera mode (**camera-control**).

### Anchor Points

Common anchors: `AAPT_NAME_TAG` (above the head), `AAPT_HEAD`, `AAPT_NECK`, `AAPT_SPINE`, `AAPT_HIP`, `AAPT_LEFT_HAND` / `AAPT_RIGHT_HAND`. Full enum, including the deprecated `AAPT_POSITION`: `{baseDir}/references/avatar-apis.md` → All Anchor Points.

### Attach to a Specific Player

```typescript
AvatarAttach.create(hat, {
	avatarId: '0x123...abc', // Target player's wallet address
	anchorPointId: AvatarAnchorPointType.AAPT_RIGHT_HAND,
})
```

`avatarId` is the target player's wallet address. On the Unity desktop explorer it can also be the `id` of an `AvatarShape` (an NPC): the lookup falls back to matching `AvatarShape.id` when no player has that address. The mobile app looks up only players' addresses (godot-explorer source, 2026-12), so there the attachment does not follow the NPC. To attach to every player in the scene (including remote ones), iterate `engine.getEntitiesWith(PlayerIdentityData)` and read `player.address` for each — guard with a marker component so you attach only once per player:

```typescript
import { PlayerIdentityData } from '@dcl/sdk/ecs'

engine.addSystem(() => {
	for (const [entity, player] of engine.getEntitiesWith(PlayerIdentityData)) {
		// player.address is the wallet address to pass as avatarId
	}
})
```

**Clicking another player:** attach an invisible `CL_POINTER` box to each remote avatar this way and put the pointer event on the box. The client's own profile (passport) hitbox overlaps it and often takes the click, nearly always on touch, so arm an `AMT_DISABLE_PASSPORTS` area over the play space while the mechanic is active (`{baseDir}/references/modifier-areas.md` → *Recipes*).

To attach the **local** player's own held item, get the address from `getPlayer()` (synchronous; `.userId`). Omitting `avatarId` attaches to the local player. For multiplayer visibility of a held/attached item, sync the anchor entity's `AvatarAttach` component (**multiplayer-sync**).

## Triggering Emotes

### Default Emotes

```typescript
import { triggerEmote } from '~system/RestrictedActions'

// Play a built-in emote
triggerEmote({ predefinedEmote: 'robot' })
triggerEmote({ predefinedEmote: 'wave' })
triggerEmote({ predefinedEmote: 'clap' })
```

Other built-in names include `'dance'`, `'fistpump'` and `'raiseHand'`; every built-in emote with a preview is in `{baseDir}/../avatar-animations/references/animation-catalog.md`.

`triggerEmote` has no `loop` field (only `triggerSceneEmote` does): a built-in emote loops or plays once by its own definition. `robot`, `clap`, `money`, `kiss`, `tik`, `hammer`, `tektonik`, `disco`, `dance` and `cry` hold until `stopEmote({})`, the player's own movement input, or another emote; the per-id flag is in the **avatar-animations** catalog.

Pass only ids from the catalog; the Explorer does not validate `predefinedEmote`. On desktop an unknown id (e.g. `'idle'`) parks an emote request that waits for a load that never succeeds, until the player moves or jumps, or 60 s pass; while it is parked the emote wheel and `stopEmote` do nothing (a later `triggerEmote` / `triggerSceneEmote` with a valid id replaces the parked request), and a looping emote already playing keeps playing until the player moves or jumps. On mobile an unknown id is logged and ignored.

### Custom Scene Emotes

**Need a clip?** Before authoring one, check `{baseDir}/../avatar-animations/references/animation-catalog.md`: animated previews of every built-in emote, and 45 ready-made `_emote.glb` files from the Creator Hub's Avatar Animations pack (sitting on stools/puffs/bean bags, chess, fishing, carry, drink, dance…) with their download and the exact `src` path to play them.

> ⚠️ **CRITICAL FILE NAMING REQUIREMENT:** The emote `.glb` file **MUST** end with `_emote.glb` (case-insensitive). This is **not** optional and **not** just a convention — the runtime rejects files that don't match this suffix.
>
> A file with any other name does not play, and the preview logs `scene emote cannot be played. It must follow the naming convention`. Rename the file on disk (e.g. `SnowballThrow.glb` → `SnowballThrow_emote.glb`).
>
> Valid: `wave_emote.glb`, `Snowball_Throw_emote.glb`, `dance_EMOTE.GLB`
> Invalid: `wave.glb`, `emote_wave.glb`, `wave_emote_v2.glb`

```typescript
import { triggerSceneEmote } from '~system/RestrictedActions'

// File MUST end with _emote.glb — rename it on disk if it doesn't
// src is the path from the PROJECT ROOT, exactly as on disk (usually under assets/)
triggerSceneEmote({
	src: 'assets/animations/Snowball_Throw_emote.glb',
	loop: false,
})
```

**Notes:**

- **`src` is the path relative to the project root, exactly as the file sits on disk** — an exact content lookup (`SceneContent.TryGetHash(src)`), with no search by file name or `_emote` suffix. A wrong path makes `triggerSceneEmote` resolve `false` with no error logged, and nothing plays. A file at `assets/animations/sit_emote.glb` needs `'assets/animations/sit_emote.glb'`; a bare `'animations/...'` only works if that folder really is at the project root. Same rule for `AvatarShape.expressionTriggerId` — see **npcs**.
- Emote plays nothing and nothing is logged, path correct: check that `.dclignore` does not exclude the file (it filters the local preview too — **deploy-scene** → `.dclignore`), that the GLB's armature root is named exactly `Armature` (**avatar-animations** → *Export one clip per file*), and that a prop's textures are **embedded in the GLB**: the client builds a scene emote from the GLB's own content hash alone, so external texture files have nothing to resolve against (**avatar-animations** → *File requirements*). The hover prompt and click still work, which makes it look like a logic bug.
- Emotes play only while the player is standing still — the player's own walking or jumping input interrupts them (a scene-driven `movePlayerTo` cancels them on desktop only: `{baseDir}/../sdk-scenes/references/mobile-parity.md`)
- If you don't want a player to interrupt an emote, freeze the player for its duration through the scene's lock owner (**advanced-input** → *One owner for the player lock*)
- **One trigger in flight at a time.** Each `triggerSceneEmote` call cancels the previous call that is still loading its clip, and that earlier promise resolves `false` (not played); `stopEmote` cancels any in-flight trigger too (unity-explorer `RestrictedActionsAPIWrapper.TriggerSceneEmote`, `StopEmote`; desktop). Rapid triggers (an attack per click, an emote per hit) therefore drop all but the last. Queue them: keep one request in flight, hold only the latest wanted emote while it loads, and send that one when the promise settles.
- Neither needs a `scene.json` permission; `ALLOW_TO_TRIGGER_AVATAR_EMOTE` is ignored (**create-scene** → `references/scene-json.md` → Required Permissions).
- Both accept an optional `mask` (upper-body-only animation) — see "Emote masks" below.
- To **create** the `.glb` (pose the official avatar rig in Blender, export, verify), see the **avatar-animations** skill.

### Stopping an emote

`stopEmote({})` from `~system/RestrictedActions` stops the local player's currently playing emote (built-in or scene emote). Useful to end a looping scene emote (`triggerSceneEmote({ src, loop: true })`) on demand — e.g. a "pick up / put down" toggle. To swap one emote for another, call `triggerSceneEmote` again directly (see "Emote masks" → *Re-triggering replaces in place*).

```typescript
import { stopEmote } from '~system/RestrictedActions'

stopEmote({}).then(({ success }) => {
	// `success` is a plain boolean (the RPC returns `SuccessResponse`).
}).catch(console.error)
```

**A looping emote outlives its feature.** A looping scene emote is avatar state, not scene state: it keeps playing after the feature that started it is gone. Call `stopEmote({})` in the feature's teardown as well as at its normal end, and keep the scene's own state reset (held item, pose flag, UI) separate from that call.

If `typeof success` reads `'object'` rather than `'boolean'`, the runtime handed the scene an unresolved promise instead of the value — a client/SDK defect, not a scene bug. Verified in the `80,-6-explorer-ui-events` test scene, which exists partly to catch it.

Scene-started **upper-body** emotes that loop pause when the player leaves the scene and resume on return.

### Detecting when an emote finishes

Every emote lifecycle event is appended to the `AvatarEmoteCommand` grow-only set on the player entity, with a `state` field (`EmoteState` enum). Works for scene-triggered emotes (`triggerEmote`/`triggerSceneEmote`), emotes the player plays via the emote wheel, AND other players' emotes (pass their entity instead of `engine.PlayerEntity`).

```typescript
import { AvatarEmoteCommand, EmoteState } from '@dcl/sdk/ecs'

AvatarEmoteCommand.onChange(engine.PlayerEntity, (cmd) => {
	if (!cmd) return
	switch (cmd.state ?? EmoteState.ES_STARTED) {
		case EmoteState.ES_STARTED:     // emote started (also the value when `state` is absent)
			break
		case EmoteState.ES_FINISHED:    // non-looping emote played to its natural end
			break
		case EmoteState.ES_INTERRUPTED: // cut short: movement/jump, teleport (desktop), another emote, stopEmote(), or scene exit
			break
	}
})
```

- `AvatarEmoteCommand` is written by the Explorer to report playback; it is read-only for the scene, and writing it plays nothing.
- `state` is an **optional** protocol field: always default it to `ES_STARTED` (`cmd.state ?? EmoteState.ES_STARTED`) rather than assuming it is present.
- **Masked (partial-body) emotes on the local player report no lifecycle events** — known limitation. A scene that needs to know when a masked clip ends must time it itself from the clip duration.
- **Keep a timeout fallback sized from the clip length** for any emote that gates gameplay (a swing, a drink): a client that omits the optional `state` makes every entry read `ES_STARTED`, and a player waiting on `ES_FINISHED` stays stuck.
- **Match events to the emote you started.** Starting an emote over another one appends `ES_INTERRUPTED` for the old one just after, on the same entity, which reads like your new emote ending. Compare `cmd.emoteUrn` with the emote you are waiting for; where you cannot, ignore events for about 0.25 s after starting (observed 2026).
- **A scene emote's `emoteUrn` names its content hash, not its path:** `urn:decentraland:off-chain:scene-emote:<scene>-<hash>-<loop>` (desktop client source). In a preview the hash happens to encode the file path, so matching by file name works locally and silently fails once deployed, where the hash is a CID. Look the hash up in `getSceneInformation({})` (`~system/Runtime`): its `content` is `{ file, hash }[]`; compare file names case-insensitively. This also identifies scene emotes playing on **other** players' entities, so their held props can be shown with no messaging.
- **Wait about 0.15 s before re-triggering a looping emote right after a one-shot reports finished.** Triggered in the same frame, the loop did not take and the avatar dropped to its idle pose (observed 2026).

### Emote masks (upper-body only)

Full-body emotes are interrupted by the player's own walking or jumping input — the default locomotion animations take over. `AvatarMask.AM_UPPER_BODY` limits the animation to the waist up, leaving the legs controlled by locomotion. This means the player can keep walking, running, and jumping while the upper body plays your animation. Use cases: carrying a crate, holding a torch, juggling, cheering while running.

`triggerEmote` and `triggerSceneEmote` both accept an optional `mask` (enum `AvatarMask`, imported from `@dcl/sdk/ecs`) that limits which bones the animation drives.

```typescript
import { AvatarMask } from '@dcl/sdk/ecs'
import { triggerSceneEmote } from '~system/RestrictedActions'

triggerSceneEmote({ src: 'assets/animations/Carry_emote.glb', loop: true, mask: AvatarMask.AM_UPPER_BODY })
```

- Only value: `AvatarMask.AM_UPPER_BODY` (= 0). Omitting `mask` plays the full-body animation (the default) — there is no `AM_FULL_BODY` value in the enum.
- Earlier speculative names `AvatarEmoteMask` / `AEM_UPPER_BODY` / `AEM_FULL_BODY` were never released — do not use them.
- `mask` applies to `triggerEmote` and `triggerSceneEmote` only. `stopEmote({})` takes no arguments (`StopEmoteRequest` is empty).
- **Loop + mask interaction:** `loop: false` with `mask: AM_UPPER_BODY` plays the upper-body animation exactly once, then returns the upper body to locomotion. `loop: true` with the mask repeats until `stopEmote({})` is called. The loop flag is respected regardless of the mask. Examples: sdk7-test-scenes `88,-13-avatar-masks` and `80,-1-scene-emotes`.
- **Mobile:** masked emotes work, and other mobile players see them as upper-body too. Other mobile gaps, including emotes from other clients: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
- **Re-triggering replaces in place:** `triggerSceneEmote` called while a masked emote is playing (a looping hold, or a short clip about to end) swaps the clip without passing through locomotion. Chain swings, or go from a hold to an action, with a plain `triggerSceneEmote` call and keep `stopEmote({})` for the moment the mechanic ends. A `stopEmote({})` before each trigger returns the upper body to locomotion for a couple of frames plus the 0.1 s blend-in, visible as an idle flicker between clips.
- **A masked emote survives scene-driven movement:** an upper-body emote keeps playing while the scene moves the player with `movePlayerTo`, instant or with `duration` (a strike combined with a lunge). Test cases: sdk7-test-scenes `88,-13-avatar-masks`, the cube row at z = 12. A full-body emote is still cancelled by the move on desktop (above).
- **Crouch or sneak:** cap speed with `AvatarLocomotionSettings` (`walkSpeed`, `jogSpeed`, `runSpeed` all set to the sneak speed), play a looping **full-body** crouch-idle only while the player stands still, and an `AM_UPPER_BODY` hunched loop while they move: a full-body emote disables the character controller while it plays (unity-explorer `CharacterEmoteSystem`), so only the masked one can ride over walking legs. Switch between them after a short settle time (about 0.15 s still), delete the locomotion settings on release, and give the toggle an `IA_ACTION_*` key plus its own `TouchScreenControls` icon on mobile (**advanced-input** → *On-screen touch controls*).
- **Masked emotes do not stack with other emotes:** starting a masked emote stops a playing full-body emote (a chair's sitting emote included) and a looping masked emote pauses while a full-body emote plays, while the glider is open and outside the scene, then resumes: end it with `stopEmote({})` (desktop, unity-explorer `SceneMaskedEmoteSystem`). A one-shot masked emote is dropped. The mask only layers over locomotion. For a seated player, play a full-body clip that contains the seated pose instead. Authoring details in **avatar-animations** → "Upper-body (masked) animations".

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

For creating NPCs (characters, shopkeepers, guards, etc.), see the **npcs** skill. It covers both the NPC Toolkit library (GLB-based, with dialogue and movement) and `AvatarShape`-based avatar NPCs.

**A lookalike of the player** (a queue of "you", a posed clone, a mirror double): **npcs** → "Copies of the player". To change the live player's own look, dress the player (above) instead of hiding them behind a copy. When feeding an `AvatarShape` from `getPlayer().avatar`, the field names differ: `eyesColor` → `eyeColor`, `bodyShapeUrn` → `bodyShape`. `VisibilityComponent` on an `AvatarShape` is untested; hide one by scaling it to near zero.

## Custom Nametag Plates (`AvatarNametag`)

Draws a plate with scene-provided text **above** an avatar's native nametag — for a rank, role, team, or title the scene assigns ("VIP", "Team Red", "Club Owner"). It does not replace the native nametag. Requires `@dcl/sdk` **7.28.0+** (not in 7.27.0 or earlier).

```typescript
import { AvatarNametag, engine } from '@dcl/sdk/ecs'

AvatarNametag.createOrReplace(engine.PlayerEntity, { label: 'Club Owner' })
```

A plain LWW component from `@dcl/sdk/ecs` — standard `create` / `createOrReplace` / `getMutable` / `getOrNull` / `deleteFrom`, no helper functions. `label: string` is required; `labelColor`, `backgroundColor`, `borderColor` are optional `Color3` fields that fall back to the native nametag's colors (border defaults to the background, so no visible border). Full field table, `label` edge cases, component ids, and the multiplayer roster pattern: `{baseDir}/references/avatar-nametag.md`.

**Valid targets:** `engine.PlayerEntity`, any remote player entity (the ones carrying `PlayerIdentityData`), and any entity with an `AvatarShape` (NPCs — see the **npcs** skill). Writes to **any other entity are silently ignored** — no error, no plate.

### Attaching to other players

Remote players are ordinary entities, so both idioms are one-liners:

```typescript
import { onEnterScene } from '@dcl/sdk/src/players'
import { AvatarNametag } from '@dcl/sdk/ecs'

onEnterScene((player) => {
	AvatarNametag.createOrReplace(player.entity, { label: rankFor(player.userId) })
})
```

```typescript
import { engine, AvatarNametag, PlayerIdentityData } from '@dcl/sdk/ecs'

for (const [entity, identity] of engine.getEntitiesWith(PlayerIdentityData)) {
	AvatarNametag.createOrReplace(entity, { label: rankFor(identity.address) })
}
```

`AvatarNametag.deleteFrom(entity)` removes the plate immediately; the native nametag is unaffected. To revert a color to its native default, use `createOrReplace` and omit the field — it clears fields you leave out, whereas `getMutable` keeps them.

### Gotchas

- **No avatar-readiness dance.** Writing to a still-loading avatar is fine — the renderer retries internally and applies the plate when the avatar is ready. Do NOT poll, delay, or try to detect avatar readiness before writing.
- **The plate is client-local and is never relayed**, and player entity ids are recycled across disconnects — resolve the entity from the user id on *every* write (both idioms above do). For everyone to see the same tags, derive them from shared data (the roster pattern in the reference) or sync the assignment: **multiplayer-sync** → "Per-player visuals are NOT automatically shared".
- **Never call `createOrReplace` while iterating `engine.getEntitiesWith(...)`.** Replacing a component can move the entity to a different archetype and invalidate the live iterator. Collect entities into an array first, then write.
- **Don't rewrite the component every tick.** Compare against `AvatarNametag.getOrNull(entity)` before writing, or the scene emits a CRDT message per player per frame.
- **`label` is a single line.** Long labels truncate with an ellipsis; there is no wrapping. For a bare colored plate with no text, use a spaces-only label (`label: '    '`; more spaces = wider plate). Setting `labelColor` equal to `backgroundColor` does **not** hide the text — the rendered text color is not an exact match to the plate, so the word stays faintly visible.
- **Colors have no alpha.** `Color3` only; there is no opacity field.
- **Mobile draws it only on the local player and on `AvatarShape` NPCs** (app 1.16.5+; older apps draw none), never on other players, so never make it the only carrier of information — mirror rank/role in a `TextShape`, a HUD list, or a color the avatar already wears.
- Plates are hidden along with the native nametag inside an `AvatarModifierArea` using `AMT_HIDE_NAMETAGS` or `AMT_HIDE_AVATARS` (see below). There is no way to keep the plate while hiding the native tag.

## Avatar Modifier Areas

`AvatarModifierArea` changes avatars inside a box region: `AMT_HIDE_AVATARS` (avatars and nametags), `AMT_HIDE_NAMETAGS` (nametags only), `AMT_DISABLE_PASSPORTS` (no profile on click), with `excludeIds` wallets left unaffected. Size it with the explicit `area: Vector3`, which wins over `Transform.scale` for the life of the component (scaling the entity or a parent later changes nothing); mirror the same numbers into `scale` so the Creator Hub agrees. `TriggerArea` is the opposite: it has no size field, and its volume is the `Transform`. Code, modifier combinations, the sizing GOTCHA, overlapping areas, switching modes at runtime and Creator Hub support: `{baseDir}/references/modifier-areas.md`.

## Avatar Locomotion Settings

Adjust the player's movement speed and jump height:

```typescript
import { engine, AvatarLocomotionSettings } from '@dcl/sdk/ecs'

// Modify run speed and jump height (set only the fields you want to change)
AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, {
	runSpeed: 14, // default is 10
	jumpHeight: 3, // default is 1
})
```

Fields (all `float`, optional) with client defaults: `walkSpeed` (1.5), `jogSpeed` (8, the default movement speed), `runSpeed` (10), `jumpHeight` (1), `runJumpHeight` (1.5), `doubleJumpHeight` (2), `glidingSpeed` (6), `glidingFallingSpeed` (1), `hardLandingCooldown` (0.75s). See `references/avatar-apis.md`.

`glidingFallingSpeed` is a **max descent cap** — it limits how fast the player falls while gliding, but does not limit upward motion. While gliding, continuous scene forces are 1.5× stronger and can lift the player; see the `player-physics` skill ("Forces while gliding").

- **No negative values.** Every field is clamped to `>= 0`; a negative value becomes `0`. Setting a field to `0` has the same effect as blocking the matching key with `InputModifier` (e.g. `runSpeed: 0` ≈ `disableRun: true`).
- **Scene beats smart wearable.** If a scene and a smart wearable both set a field, the **scene's** value wins.
- **Scene bounds only.** The component affects the player solely while they are inside the scene's bounds, and only the local player — to change another avatar's locomotion, the code must run on *their* client.
- **Enforcing the defaults is a real use case:** a parkour or racing scene can write the default values explicitly so a smart wearable can't give its owner an advantage.

**Creator Hub / Inspector support:** the **Player** entity's **+** menu adds **Locomotion Settings** (empty fields show the default in grey and keep it; a negative value becomes 0) and **Input Modifier** (*Freeze the player* plus one checkbox per movement), written on `engine.PlayerEntity` with no script. When the scene also has a **Locomotion Settings** or **Restrict Actions** smart item, that item rewrites the component at scene start, so its values win, and the panel warns: *"This scene has a … smart item. It sets this component when the scene starts, and its values replace the ones here."* Keep one source per component. Alternatively, a **"Locomotion Settings"** smart item (`utils` category, id `f0fdd9ac-5451-4d84-9964-ea437b11b211`) ships in the Smart Items pack. It is a `asset-packs::Script` item (`locomotion-settings.ts`, class `LocomotionSettings`) whose nine params are `Slider` fields seeded with the SDK defaults above, so a no-code user gets the same component without writing TypeScript. `start()` calls `AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, {...})`; it exposes two `@action`s — **Apply** (re-write the configured values) and **Restore Defaults** (`AvatarLocomotionSettings.deleteFrom(engine.PlayerEntity)`), so other smart items can trigger a speed boost and undo it. Its placeholder is an editor-only cube (`asset-packs::Placeholder`), invisible in-world. Use the smart item when other items must trigger a change at runtime (Apply / Restore Defaults); for fixed values, the **Player** entity's component is simpler. Either beats hand-built entities when the scene is open in the Creator Hub (see **creator-hub-mcp** `place_smart_item`).

## Restrict Locomotion (InputModifier)

To freeze or restrict the player's movement (cutscenes, locked interactions, an emote the player must not interrupt), put an `InputModifier` on `engine.PlayerEntity`: flags, behavior while frozen and the cutscene pattern are in **advanced-input** → *InputModifier (Movement Restriction)*. The teleport-lock example below shows it paired with `movePlayerTo`.

## Teleporting the Player

**`movePlayerTo` from `~system/RestrictedActions` is the only way to relocate the player to a position.** Setting `Transform.getMutable(engine.PlayerEntity).position` does NOT work (see the read-only warning at the top of this file). For sustained forces (lift, knockback, push, wind), use the `player-physics` skill instead — `movePlayerTo` is for explicit teleports/slides, not for forces.

`movePlayerTo` accepts:

- `newRelativePosition` — where to move the player (scene-relative `Vector3`)
- `cameraTarget` _(optional)_ — a point in space for the camera to face after moving
- `avatarTarget` _(optional)_ — a point in space for the avatar to face after moving
- `duration` _(optional)_ — transition time in seconds; if provided, movement can be awaited. Without it the promise resolves before the player has moved — see *Instant teleport*

**Constraints:**

- The player must already be inside the scene's bounds for this to work
- No player gesture needed: it can run from a timer (e.g. a respawn). Per-action gesture and confirmation rules: **scene-runtime** → *Restricted Actions*
- The target position must also be within the scene's bounds
- During the transition the avatar passes through colliders (verified: a `CL_PHYSICS` obstacle placed in the path is passed through)
- Needs no `scene.json` permission; `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE` is ignored
- All fields except `newRelativePosition` are optional — `cameraTarget` and `avatarTarget` may each be omitted or used independently
- The target Y may be elevated (e.g. `y: 12`) to place the player on a raised platform, not just ground level
- The desktop Explorer keeps a flat ground collider at y = 0 under every parcel of the scene, so the player never falls below 0 (mobile not checked). A fall-reset for a raised island or platform must test a height above the ground and below the island's underside (e.g. `y < islandY - 1`); a `y < 0` check never fires, the player just lands on the ground.
- **One call per move, never one per frame.** Calling it every frame or every few ticks to carry the player (a conveyor, a ride, a follow, knockback) makes each call a separate teleport, overriding the player's own movement every time. Carry them on a moving collider they stand on (**animations-tweens** → *Moving or removing a floor the player stands on*), push them with forces (**player-physics**), or make one move with `duration`.
- To rotate the avatar without moving it, pass the current position as `newRelativePosition` and a facing point as `avatarTarget` (the [`80,-4-restricted-actions`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions) "Rotate Avatar" buttons). Rules for that turn:
  - **Never pass a `newRelativePosition` lower than the feet** (such as the height of an item being picked up; `avatarTarget` is only a point to face and may be at any height). The desktop client applies the target as given, with no ground snap or push-out (unity-explorer `TeleportCharacterSystem.cs`), so a target below the floor surface leaves the capsule inside the floor and the player can drop through it. Use the player's own position, lifted about 0.1 m as a margin.
  - **Skip it while the player is moving**: the position you read is a tick or more old, so the move pulls a walking player back.
  - **On mobile it turns the camera too.** With `avatarTarget` alone the mobile client turns the body, avatar and camera to the point (godot-explorer `handle_restricted_actions.rs`); the desktop client turns only the avatar (and in first person its facing follows the camera again on the next physics tick). Skip a cosmetic turn on mobile when the player's view must stay put, deciding after platform detection (**advanced-input** → *Platform detection*).

### Instant teleport

```typescript
import { movePlayerTo } from '~system/RestrictedActions'

void movePlayerTo({
	newRelativePosition: Vector3.create(8, 0, 8),
	cameraTarget: Vector3.create(8, 1, 12),
	avatarTarget: Vector3.create(8, 1, 12),
})
```

**The instant form resolves before the move happens.** Without `duration` the promise resolves `true` as soon as the teleport is queued (verified in the Explorer's `GlobalWorldActions.MoveAndRotatePlayerAsync`: the instant path adds a teleport intent and returns). Code chained with `await` or `.then` runs while `Transform.get(engine.PlayerEntity)` still holds the old position, and the teleport that lands a moment later interrupts an emote started there (desktop; the mobile app keeps the emote playing. Observed: a killcam avatar appeared aiming from its old spot, then jumped). To act after arrival, poll the player position each frame until it is within ~0.2 m of the target, capped at ~1.5 s (the recipe that worked; X/Z only, so a height difference between the target and the reported position cannot stall the wait):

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

**Judge arrival by the position, not the answer.** On mobile the call resolves `{}` at once, with no `success` field, and on desktop it answers `true` before the player has moved (above). Logic that re-arms on the position (a teleporter, a zone) then fires again and sends the player back. Keep a `teleporting` flag from the call until the position arrives or the wait times out, and log the answer instead of branching on it.

**Move the player before you build colliders where they stand.** When a scene swaps geometry in the same space (levels, rooms, rounds), a collider that appears around the avatar makes the Explorer push it out, possibly out of the scene, and from then on `movePlayerTo` resolves `false` without moving anyone: the Explorer refuses it while the scene is not the player's current scene (unity-explorer `RestrictedActionsAPIImplementation.TryMovePlayerToAsync`). Freeze the player, `movePlayerTo` the new spawn, and spawn the new colliders when the move has landed, ignoring answers from a superseded load (a load counter). A new `movePlayerTo` call cancels the promise of a `duration` move still running; an instant move has already resolved `true` when it was queued, so there is nothing to cancel (unity-explorer `RestrictedActionsAPIWrapper.MovePlayerTo`, `GlobalWorldActions.MoveAndRotatePlayerAsync`).

### Smooth transition with duration

When `duration` is set, `movePlayerTo` is awaitable. The avatar plays walk, jog or run from the move's speed and passes through colliders, which makes it the tool for a dash or lunge that should look like running (clamp the destination; impulses play no leg animation): **player-physics** → *Moving the player*. The resolved value has a `success` boolean — `false` if the player interrupted the movement with input. **Mobile ignores `duration`**: the player arrives at once and the call resolves `{}`, so test `success === false`, never `!success`.

```typescript
import { movePlayerTo } from '~system/RestrictedActions'

async function teleport() {
	const result = await movePlayerTo({
		newRelativePosition: Vector3.create(1, 0, 1),
		cameraTarget: Vector3.create(8, 1, 8),
		duration: 2,
	})
	if (result.success === false) {
		console.log('Movement was interrupted by the player')
	}
}
```

### Prevent the player from interrupting a transition

Combine a movement lock with `movePlayerTo` for the duration. Take it through the scene's lock owner (**advanced-input** → *One owner for the player lock*): a bare `InputModifier.deleteFrom` at the end would also free a player another feature locked.

```typescript
import { movePlayerTo } from '~system/RestrictedActions'

import { lockPlayer, unlockPlayer } from './playerLock' // the scene's single InputModifier owner (advanced-input)

async function lockedTeleport() {
	lockPlayer('teleport', { disableAll: true })
	try {
		await movePlayerTo({
			newRelativePosition: Vector3.create(1, 0, 1),
			cameraTarget: Vector3.create(8, 1, 8),
			duration: 2,
		})
	} finally {
		unlockPlayer('teleport') // releases this lock only; other features' locks stay
	}
}
```

## Avatar Change Listeners

`AvatarBase.onChange` (appearance, name) and `AvatarEquippedData.onChange` (wearables) on `engine.PlayerEntity` or a remote player's entity: `{baseDir}/references/avatar-apis.md` → Avatar Change Listeners. Which profile items are visible (`AvatarEquippedData.wearables`): `{baseDir}/references/scene-wearables.md`. Emote playback: *Detecting when an emote finishes*. Wallet checks with `getPlayer()` and `isGuest` before showing avatar items: **nft-blockchain**.

## Who is talking (`AvatarBase.talking`)

`AvatarBase.talking?: boolean` reports voice-chat activity for any player in the scene, local or remote: `true` speaking, `false` silent, `undefined` when the engine reports no voice activity at all. Scan it with `engine.getEntitiesWith(AvatarBase)` — `onProfileChanged` deliberately ignores it, so a profile listener will never see it flip. Distinct from `AvatarShape.talking`, the scene-to-engine flag that fakes voice bars on an NPC avatar (**npcs**). The three states, the no-parenting-to-remote-players gotcha and the `AvatarAttach` marker recipe: `{baseDir}/references/avatar-apis.md` → *Voice activity*.

## Example scenes

Engine-team test scenes for attachments, emotes, masks, `movePlayerTo`, modifier areas, nametag plates, scene wearables and `InputModifier`: `{baseDir}/references/test-scenes.md`.

For component field details, see `{baseDir}/../sdk-scenes/references/components-reference.md`.
For anchor points, emote names, and event callbacks (including when `onEnterScene` / `onLeaveScene` fire for the local player, who is tracked by position against the scene's parcels), see `{baseDir}/references/avatar-apis.md`.
For `AvatarNametag` fields, edge cases, and the multiplayer roster pattern, see `{baseDir}/references/avatar-nametag.md`.
For `AvatarShape` on player entities, scene `.glb` wearables and `AvatarEquippedData.wearables`, see `{baseDir}/references/scene-wearables.md`.
