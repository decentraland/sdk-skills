# Teleporting: turning in place and swapping geometry

Companion to **player-avatar** → *Teleporting the Player*; read that first.

## Turn the avatar without moving it

Pass the current position as `newRelativePosition` and a facing point as `avatarTarget`.

- **Never pass a `newRelativePosition` lower than the feet** (such as the height of an item being picked up; `avatarTarget` is only a point to face and may be at any height). The desktop client applies the target as given, with no ground snap or push-out, so a target below the floor surface leaves the capsule inside the floor and the player can drop through it. Use the player's own position, lifted about 0.1 m as a margin.
- **Skip it while the player is moving**: the position you read is a tick or more old, so the move pulls a walking player back.
- **On mobile it turns the camera too.** With `avatarTarget` alone the mobile client turns the body, avatar and camera to the point; the desktop client turns only the avatar (and in first person its facing follows the camera again on the next physics tick). Skip a cosmetic turn on mobile when the player's view must stay put, deciding after platform detection (**advanced-input** → *Platform detection*).

Example: the "Rotate Avatar" buttons in [`80,-4-restricted-actions`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions).

## Move the player before you build colliders where they stand

When a scene swaps geometry in the same space (levels, rooms, rounds), a collider that appears around the avatar makes the Explorer push it out, possibly out of the scene. From then on `movePlayerTo` resolves `false` without moving anyone, because the scene is no longer the player's current scene.

1. Freeze the player.
2. `movePlayerTo` the new spawn.
3. Spawn the new colliders when the move has landed (`teleportThen` in `SKILL.md`), ignoring answers from a superseded load (a load counter).

A new `movePlayerTo` call cancels the promise of a `duration` move still running. An instant move has already resolved `true` when it was queued, so there is nothing to cancel.
