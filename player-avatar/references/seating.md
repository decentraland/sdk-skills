# Seating the player on a prop

Companion to **player-avatar**: the order that makes `movePlayerTo`, the emote and the lock owner work together for a chair, bench, stool or bar seat.

## Steps

1. **Compute the seat spot from the prop's world transform**, so the seat works under any parent: `getWorldPosition(engine, seat)` plus the seat offset rotated by `getWorldRotation(engine, seat)` (both from `@dcl/sdk/ecs`). The facing point is the seat spot plus the seat's forward vector. Measure the offset (below) rather than tuning it by eye.
2. **Lock movement for the move** through the scene's lock owner (**advanced-input** → *One owner for the player lock*), with walk, jog, run and jump disabled.
3. **Take the seat's physics collider out of the way** for as long as the player sits, so it does not push the avatar off: keep only the pointer layer (`invisibleMeshesCollisionMask: ColliderLayer.CL_POINTER` on a `GltfContainer`, or the `MeshCollider` mask) so the seat stays clickable.
4. **Move and face:** `movePlayerTo({ newRelativePosition: seatSpot, avatarTarget: facingPoint })`. The instant form resolves before the player has moved, and on desktop a move cancels a running emote, so start the emote only once the player has arrived (`SKILL.md` → *Instant teleport*, `teleportThen`).
5. **Play the sitting emote:** a looping built-in (`triggerEmote({ predefinedEmote: 'sittingChair1' })`, ids in **avatar-animations** → `references/animation-catalog.md`) holds the pose with no re-trigger. A custom seated clip: **avatar-animations** → *Upper-body (masked) animations* → *Seated player*.
6. **Unlock**, so the player can stand up by moving.
7. **Stand up on the first movement input:** poll `inputSystem.isTriggered(InputAction.IA_FORWARD | IA_BACKWARD | IA_LEFT | IA_RIGHT | IA_JUMP, PointerEventType.PET_DOWN)` (one call per action) in a system that runs only while seated. The player's own movement already cancels the emote; the scene restores the seat's collider mask and clears its "seated" state, then removes the system.

## Measure a seat offset

1. Attach an empty entity to `AAPT_HIP` and play the sitting emote.
2. Read its `Transform` on desktop (`Transform.get` in scene code, or the Explorer MCP's `get_entity_details`, **unity-explorer-mcp**). Its `position` is the hip's offset from the player root, in world axes (`SKILL.md` → *Avatar Attachments*).
3. Turn that offset into the chair's frame using the player's facing, then place the player root so the hip lands on the seat.

For scale: during `sittingChair` the hip sat about 0.37 m behind the avatar root, and a 0.38 m seat offset worked. Those values come from one body and one emote, so measure your own.

## Gotchas

- Release on every exit path, not just step 7: the player teleporting away, leaving the area, or the feature being torn down must also restore the collider and release the lock reason.
- The mobile app keeps an emote playing across `movePlayerTo` (**sdk-scenes** → `references/mobile-parity.md`), so do not rely on a move to end the sit there.
- To turn the avatar without moving it (a swivel chair), pass the current position as `newRelativePosition` and the new facing point as `avatarTarget`. On mobile that call turns the camera to the point too (`references/teleporting.md`).
