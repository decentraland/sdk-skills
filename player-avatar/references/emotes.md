# Emotes: troubleshooting, events and masks

Companion to **player-avatar** → *Triggering Emotes*; read that first.

## A scene emote plays nothing

The hover prompt and click still work, so it looks like a logic bug. Only a wrong file name is logged (in the preview). Check in order:

1. The file name ends in `_emote.glb`, and `src` is the path from the project root (`SKILL.md`). `'animations/...'` works only if that folder really is at the project root.
2. `.dclignore` does not exclude the file. It filters the local preview too (**deploy-scene** → `.dclignore`).
3. The GLB's armature root is named exactly `Armature` (**avatar-animations** → *Export one clip per file*).
4. A prop's textures are **embedded in the GLB**: external texture files never load for a scene emote (**avatar-animations** → *File requirements*).

## Rapid triggers

Each `triggerSceneEmote` call cancels the previous call that is still loading its clip, and that earlier promise resolves `false` (not played); `stopEmote` cancels any in-flight trigger too (desktop). Triggers in quick succession (an attack per click, an emote per hit) therefore drop all but the last. Queue them: keep one request in flight, hold only the latest wanted emote while it loads, and send that one when the promise settles.

`stopEmote({})` resolves `{ success: boolean }`. If `typeof success` reads `'object'`, the runtime handed the scene an unresolved promise: a client/SDK defect, not a scene bug.

## Detecting when an emote finishes

The Explorer appends every emote lifecycle event to the `AvatarEmoteCommand` grow-only set on the player entity. It covers scene-triggered emotes, emotes from the player's emote wheel, and other players' emotes (pass their entity instead of `engine.PlayerEntity`). It is read-only for the scene: writing it plays nothing.

```typescript
import { AvatarEmoteCommand, EmoteState, engine } from '@dcl/sdk/ecs'

AvatarEmoteCommand.onChange(engine.PlayerEntity, (cmd) => {
	if (!cmd) return
	switch (cmd.state ?? EmoteState.ES_STARTED) { // `state` is optional: always default it
		case EmoteState.ES_STARTED:
			break
		case EmoteState.ES_FINISHED:    // non-looping emote played to its natural end
			break
		case EmoteState.ES_INTERRUPTED: // cut short: movement/jump, teleport (desktop), another emote, stopEmote(), or scene exit
			break
	}
})
```

- **Masked emotes on the local player report no lifecycle events** (known limitation). Time them from the clip duration.
- **Keep a timeout fallback sized from the clip length** for any emote that gates gameplay (a swing, a drink): on a client that omits `state` every entry reads `ES_STARTED`, and a player waiting on `ES_FINISHED` stays stuck.
- **Match events to the emote you started.** Starting an emote over another one appends `ES_INTERRUPTED` for the old one just after, on the same entity, which reads like your new emote ending. Compare `cmd.emoteUrn` with the emote you are waiting for; where you cannot, ignore events for about 0.25 s after starting.
- **A scene emote's `emoteUrn` names its content hash, not its path:** `urn:decentraland:off-chain:scene-emote:<scene>-<hash>-<loop>` (desktop). In a preview the hash happens to encode the file path, so matching by file name works locally and silently fails once deployed, where the hash is a CID. Look the hash up in `getSceneInformation({})` (`~system/Runtime`): its `content` is `{ file, hash }[]`; compare file names case-insensitively. This also identifies scene emotes playing on **other** players' entities, so their held props can be shown with no messaging.
- **Wait about 0.15 s before re-triggering a looping emote right after a one-shot reports finished.** Triggered in the same frame, the loop does not take and the avatar drops to its idle pose.

## Emote masks (upper-body only)

`AvatarMask.AM_UPPER_BODY` limits an emote to the waist up and leaves the legs to locomotion, so the player keeps walking, running and jumping while it plays: carrying a crate, holding a torch, cheering while running.

```typescript
import { AvatarMask } from '@dcl/sdk/ecs'
import { triggerSceneEmote } from '~system/RestrictedActions'

triggerSceneEmote({ src: 'assets/animations/Carry_emote.glb', loop: true, mask: AvatarMask.AM_UPPER_BODY })
```

- `AM_UPPER_BODY` (= 0) is the only value. Omit `mask` for a full-body emote; there is no `AM_FULL_BODY`. `triggerEmote` accepts `mask` too.
- **Loop is respected:** `loop: false` plays once, then returns the upper body to locomotion; `loop: true` repeats until `stopEmote({})`.
- **Masked emotes do not stack with other emotes**. The mask only layers over locomotion. On desktop:
  - Starting a masked emote stops a playing full-body emote, a chair's sitting emote included. For a seated player, play a full-body clip that contains the seated pose instead.
  - A looping masked emote pauses while a full-body emote plays, and while the glider is open, then resumes: end it with `stopEmote({})`. A one-shot masked emote is dropped.
- **Re-triggering replaces in place:** `triggerSceneEmote` called while a masked emote is playing swaps the clip without passing through locomotion. Chain swings, or go from a hold to an action, with plain calls, and keep `stopEmote({})` for the moment the mechanic ends: before each trigger it shows as an idle flicker between clips (a couple of frames plus the 0.1 s blend-in).
- **A masked emote survives scene-driven movement:** it keeps playing while the scene moves the player with `movePlayerTo`, instant or with `duration` (a strike combined with a lunge).
- **Leaving the scene** pauses a looping masked emote; it resumes on return.
- **Mobile:** masked emotes work, and other mobile players see them as upper-body too. Other gaps, including emotes from other clients: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
- Authoring: **avatar-animations** → *Upper-body (masked) animations*. Example scenes: `88,-13-avatar-masks` and `80,-1-scene-emotes` (`test-scenes.md`).

### Crouch or sneak

1. Cap speed with `AvatarLocomotionSettings` (`walkSpeed`, `jogSpeed`, `runSpeed` all set to the sneak speed); delete the settings on release.
2. Play a looping **full-body** crouch-idle only while the player stands still, and an `AM_UPPER_BODY` hunched loop while they move: a full-body emote disables the character controller while it plays, so only the masked one can ride over walking legs.
3. Switch between them after a short settle time (about 0.15 s still).
4. Give the toggle an `IA_ACTION_*` key plus its own `TouchScreenControls` icon on mobile (**advanced-input** → *On-screen touch controls*).
