# Sizing architecture for the third-person camera

Read this before building or scaling a room, corridor, doorway, stairs or ramp. Companion to **add-3d-models** → *RULE: Scale interiors up for the third-person camera*.

The default camera sits behind and above the avatar: it crowds the ceiling, the avatar fills the frame, and ordinary rooms read as corridors. The extra headroom is for the camera. Where a `CameraModeArea` forces first person (**camera-control**) it is not needed inside that area, but the avatar, collider, step and slope limits below still apply. Everywhere else players start in third person and switch freely, so size for third person.

| Element | Real-world | Build it at |
| --- | --- | --- |
| Ceiling height | 2.5–3 m | **5–6 m** |
| Doorway / opening on a main route | ~2.1 m × 0.9 m | **~4 m tall, ≥3 m wide** |
| Corridor width | 1.2–1.8 m | **4 m+** |
| Any gap the avatar must walk through | | **≥1.2 m clear** (0.75 m needs near-exact alignment) |
| Stairs | ~0.18 m rise × 0.28 m tread | **rise ≤ 0.25 m** (hard limit ~0.4 m), tread ≥ 0.3 m, width as a corridor |
| Ramps | | **≤ 30°** for easy walking (hard limit 46°) |

Ceiling, doorway and corridor sizes are staff design guidance, not engine limits (4 m ceilings and 2.8 m doorways read cramped). Stair and ramp targets are comfort margins; only the "hard limit" values come from the engine.

## What the numbers are sized against

Measured on the desktop Unity Explorer; the mobile client approximates these values (**player-physics**).

- **Avatar:** ~1.90 m to the top of the head and ~0.61 m across the shoulders, both body shapes; hair and hats add height.
- **Collider:** a capsule of 0.3 m radius (0.6 m wide), skin width 0.08 m. A beam whose underside is **1.80 m** above the floor stops the avatar; at **1.85 m** it passes and grazes the hair. Give anything walked under **≥ 2.0 m** clear, more in the oversized style above. A low beam also pulls the camera in.
- **Steps:** the step offset is 0.35 m, but the avatar walks up a **0.40 m** ledge and is stopped by **0.45 m**. Anything above ~0.4 m needs a jump and becomes a jump puzzle.
- **Slopes:** the limit is **46°**: 44° is walkable, 48° stops the avatar at its foot. The avatar slides off steeper surfaces.
- **Camera:** it orbits **~4.5 m** from a point about **2 m above the player's feet** (60° FOV). In open ground it sits ~4.4 m behind the player and 2.2–3.2 m above the feet, depending on pitch.
- **Camera obstacle avoidance** pulls the camera forward whenever a wall or ceiling comes between it and the avatar. That is the cramped feeling. A wall 2.35 m behind the player pulled it in to 2.15 m; under a 1.85 m beam it dropped to ~1.9 m height, 0.4 m behind the player. Rooms where players turn around therefore read best at **~9 m across or more**, twice the orbit radius (derived from the camera rig, not from a playtest).

## Applying it

- **Keep hand-scale props near human scale.** Chairs, desks, counters, railings, screens and signage stay roughly life-size, so the avatar still reads as a person. Scaling the furniture with the envelope rebuilds the cramped feeling one size larger.
- **A catalog building** takes its `scale` from the oversized figure, not the realistic one.
- **Plan floor area with these numbers**: oversized rooms need more parcel area (**composites** Step 0).
- **Judge it from the retail camera**, never from a free camera or the editor viewport, which can sit outside the geometry. Walk the route in `third_person` and screenshot from there (**unity-explorer-mcp**). If the camera clips the ceiling or the avatar's head crowds the top of the frame, the room is too short.
- **Walk every opening before detail work.** Export the greybox and walk the avatar through each doorway with production collider settings: opening width and height, no collider on thresholds or crosspieces, faces readable from both sides. The bounds audit only proves the model sits inside the parcels, not that the player can get in.
