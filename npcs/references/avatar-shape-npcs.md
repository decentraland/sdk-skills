# AvatarShape NPCs: emote, locomotion and wearable internals

Read this when an `AvatarShape` NPC must hold a custom pose, move while emoting, hide and reappear, or copy the player. The one-line rules are in `SKILL.md` → Approach 2.

## Custom clips do not loop on an `AvatarShape`

The Explorer plays every scene emote on an `AvatarShape` with `loop: false`, whatever the clip's own flag. Only the embedded looping emotes (`{baseDir}/../avatar-animations/references/animation-catalog.md`) hold a pose. A clip that loops on the live player via `triggerSceneEmote({ loop: true })` still plays once here.

For a sustained custom pose, author one long clip and bump `expressionTriggerTimestamp` shortly before it ends. **Each restart blends in from the idle pose**, even when the clip's first and last frames match, so a 3 s clip visibly re-poses every cycle. Make held and idle clips 10–15 s of repeated cycles (e.g. five identical 3 s breaths), which holds steady on desktop.

## Moving the NPC cancels the emote

Writing `Transform.position`, or running a `Tween` on it, while an emote plays drops the emote and the avatar falls back to its walk cycle. To move an NPC **during** an emote (sink through the floor while screaming, slump sideways), bake the translation into the `_emote.glb` as root/hips motion; the Explorer plays that back on an `AvatarShape`.

## Hiding an `AvatarShape`

Moving it out of sight (e.g. underground) makes it visibly *walk* there. Set `Transform.scale` to near zero (`0.001`) and restore it afterwards. `VisibilityComponent` has no effect on an `AvatarShape` (desktop). Primitives, GLBs, `AvatarShape`, nametags, lights and colliders each hide differently: check the recipe per kind.

## No masked emotes on NPCs

`mask?: AvatarMask` (upper-body only) exists only on `TriggerSceneEmoteRequest`, i.e. the player's own `triggerSceneEmote`. `PBAvatarShape` has no mask field.

## Locomotion is engine-driven: no frame-by-frame puppeting

- Each frame an `AvatarShape` walks toward the authored `Transform.position` at 4 m/s, or faster once the target is 1.5 m or more away. That faster speed depends on frame rate: about 5.7 m/s at 60 fps, 7.3 at 30, the nominal 10 m/s only below ~17 fps.
- It **turns to face its direction of travel** (slerp, 6.5/s); the authored rotation applies only once it has arrived.
- A `Tween` on position suppresses the engine move and a `Tween` on rotation suppresses the auto-facing, but an entity holds one `Tween`, so you cannot own both.

Fed the player's mirrored position, by per-frame `Transform` writes or a continuous move tween, a double trails at walking pace and spins round when the player backs up.

For a mirror double, a shadow, a replay ghost or anything that must match the player's pose every frame, use a **rigged humanoid GLB** with an `Animator` (idle / walk clips switched from the player's speed) and write its `Transform` directly each frame. The trade: it does not wear the player's look. To find one, grep `{baseDir}/../add-3d-models/references/model-catalog.md` for `character/` rows whose `[anim: …]` lists `idle` and `walk` (e.g. `base-character`, `berserker-npc`; `arissa3` has idle + running). `mannequin` returns display dummies with no clips.

## What a copy of the player can visibly differ in

Decided by wearable *categories*, which you can read from the catalyst:

```
https://peer.decentraland.org/lambdas/collections/wearables?wearableId=<urn>&wearableId=<urn>
```

Each entry returns `data.category`, `data.hides`, `data.replaces` and `data.representations[].overrideHides` / `.overrideReplaces` (e.g. `urn:decentraland:off-chain:base-avatars:red_bandana` → `category: "tiara"`, `replaces: ["mask","hat","helmet"]`). Use it to pick swaps that will show. A hidden wearable cannot be forced to render: `forceRender` exists in the `AvatarShape` type, and the desktop client ignores it.

**Fallback that always shows:** vary the copy's `Transform` scale, e.g. taller `1.07`, shorter `0.93`, broader `1.10`.

## Unconfirmed

Owner reports, not source-verified. Confirm in-world before designing around them.

- The **first** `expressionTriggerId` pointing at a scene `_emote.glb` shows a visible delay on an NPC (clip load). Playing it once on an off-screen `AvatarShape` at scene start was tried, with unconfirmed effect.
- A worn **skin** replaces the whole body, so added wearables, hair, skin colour and eye colour do not show on the copy. A **helmet** hides hair, headwear, earrings, eyewear and beard.
- Animated or non-uniform `Transform.scale` (squash on the beat, stretch, growing) read badly to one owner; a static uniform scale did not.
