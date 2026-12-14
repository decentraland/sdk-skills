# Changing levels

Choose by what changes and when it changes. Check whether the edit affects support, clearance,
access, or a route's cost before scheduling work.

| Change | First implementation | Failure control |
| --- | --- | --- |
| A known set of rooms is rearranged between rounds | Bake modules offline with the agent profiles they support. Assemble them using the round layout and connect explicit room portals. | A rotated connector connects only to its matching floor and direction. An absent connector leaves the goal unreachable. |
| Buildings or irregular surfaces generate a new round | Combine the placed collision templates and static ground, then bake once before releasing NPCs. When the level is already laid out on cells, consider routing between passable cells and explicit floor links. [Cell graph recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#use-these-recipes-in-your-generator) | Required spawn-to-objective routes succeed and a disconnected target remains disconnected. |
| A door or gate changes access | Use flags/filters or an authored door action. Recheck state and the actual swept volume during crossing. | A permitted NPC takes the portal; a restricted NPC sees the blocker or detours. |
| An avatar or moving NPC briefly crosses a route | Start with local avoidance and progress checking. | Two groups sharing a chokepoint make progress without losing body clearance or starved agents. |
| Temporary blocks affect prepared tiles | Use Detour TileCache to cut supported box or cylinder obstacles into prepared layers, or use a collision-backed local repair. | An old corridor cannot move through the new obstacle. |
| A wall, ramp or walkable deck changes shape | Replace affected tiles or publish a complete prepared revision. Include affected seams and adjacent floors. | Removing the ramp disconnects the deck from below while routes within the deck still work. |
| A wide surface breaks in arbitrary positions | Generate seeded changes during play. Compare full rebuild, dirty-tile replacement, and an alternative representation if the level exposes suitable cells or constraints. | A swept step on the old route is rejected immediately. Reroute only where the current profile fits; a start or goal with no support skips search. |

[Procedural floors and layout engines](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#layouts-and-search)
· [Random bridge damage](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#random-bridge-damage)

For generated multi-floor maps, give each connector a stable ID, entry and exit floor IDs
and anchors, direction, allowed profiles and action. Include timing for a lift that has to
wait. Exercise a rotated room, a scout-only ladder with a stair alternative, a one-way drop
and a lift with an occupied transfer landing. Shared XZ alone establishes no connection.

## Spawn or move GLBs

For known buildings that move every round, extract each asset's physical triangles once offline
with the kit's `glb-surfaces.mjs`. Save them in model-local SDK axes. Include interior floors,
stairs and ramps if NPCs must enter buildings. Generate **one** layout with position, rotation
and scale. Use that layout both to spawn the SDK entities and to place the collision templates.
The [procedure](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#procedural-glb-buildings)
runs entirely from SDK7 scene code and prepared data once the Node extraction is done.
Take the layout, runtime bake and scene wiring from the procedural GLB recipe. Wait for
`GltfContainerLoadingState` to report completion, verify the loaded colliders with rays, and
validate routes from the combined input before enabling the NPCs. When a model merely changes
appearance, reuse the existing navigation if its physical contribution stays the same.

[Layout and transformed inputs](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/src/procedural/glb-round-layout.ts)
· [Runtime bake and queries](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/src/procedural/glb-round-navigation.ts)
· [Loading and collider checks](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/src/procedural/glb-round-scene.ts)

`GltfContainer` loads the model and colliders in Explorer. SDK scene code gets ray hits against
them, while the bake needs the input triangles or proxies. For a runtime-only asset, supply
collision data alongside the asset or use a compatible decoder if scene code can obtain the raw
bytes. Raycasts can verify that the loaded ramp or wall sits where the bake expects it.
Account for body width and height in clearance checks.

For fixed assets, try prepared rooms when round-start bake time becomes an issue. Include
rotated and scaled placements in validation. A rigid room mesh plus portal graph works for
rigid placements and compatible entrances. If placement changes scale, validate a
scale-specific bake or bake the transformed triangles to preserve clearance in scene units.

[Runtime GLB recipe and rotation/removal checks](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#spawn-move-or-remove-glbs-at-runtime)

## Publish an update safely

Apply current support and collision rules before following more waypoints. If the floor falls
out, stop or enter the movement controller's fall/recovery state even while a rebuild is queued.
For dirty tiles, include the union of the old and new geometry bounds plus the bake border.
A successfully rebuilt empty tile must remove its old polygons. Mark work with a mesh revision,
discard late work from earlier revisions, and publish coupled floors together when all their
tiles and links are ready. Test both result orders and an out-of-date reply. Keep the prior
valid mesh resources on a failed rebuild; enforce current collision and support on any usable old route.
Reproject and refresh affected corridors. Distinguish search failure from missing support and
from a pending update.

Time the full edit-to-route interval, including queue wait, bake and activation. Measure
affected tiles and peak cost alongside the time until a new route can be followed. A TileCache
obstacle update is useful for supported obstacle shapes; edits to walkable surfaces may need
tile regeneration. navcat's `generateTiledNavMesh` runs the whole preset in one call. To
spread local work across updates, use lower-level tile operations with a measured budget.
The scene-thread demo and Node worker runner have different timing scopes; verify worker and
runtime support on the target client. A local repair can cover a temporary obstruction while
a global update is pending.
[Coupled floors and dirty tiles](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#coupled-floor-edits)

For the lab's random bridge test, the generated cuts are off-grid rectangles on a planar
deck. Keep the seed and edit/repair sequence together. Compare dirty versus full rebuilding
within the same backend, then use native rays to check restored, missing and unaffected support.
The raster bridge example works in deck-local `y = 0`; transform both geometry and queries
for an elevated flat deck. [Random hole generator and controls](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/procedural.md#random-bridge-damage)
