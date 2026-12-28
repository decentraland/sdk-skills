# Camera & movement reference

## Aiming the camera

- **`move_to` is a teleport**: the avatar's transform is set directly, or lerped over `durationSec`, with no locomotion or physics; what scenes notice, and when to `walk` instead: Movement in [`interaction.md`](interaction.md). Its `lookAt*` turns the avatar, then aims the camera exactly as `look_at` does.
- `walk` and `screenshot` follow the *camera*, so confirm `camera.rotationEuler.y` before a precise line or any leg near a parcel edge: a wrong facing can carry the player off the scene (`scene: null`, "no running current scene").
- `look_at` lines the third-person camera up through the avatar, so the avatar occludes exactly the thing you framed. To photograph a subject, first `move_to` a spot offset sideways from the camera→subject line, then `look_at`.
- `look_at` reports `aimErrorDegrees`, the angle still left after the camera settled. ~0 is a clean aim; a large value plus a warning means a rig limit or a scene-controlled camera stopped it. Feed real target coordinates: do not inflate `y` to compensate.
- **Looking up in third person stalls well before the pitch clamp** (about -54°): aiming at even a shallow raised target can park the camera around -22° of pitch, because collision shortens the orbit boom near the ground. Backing away does not reliably fix it. For anything meaningfully above eye level, `set_camera_mode first_person` and `look_at`: it reaches -89°.
- **Small residuals (4-10°) are routine in third person and usually harmless**: `click_entity`/`hover_entity`/`press_input` raycast toward the **requested world point**, not the reticle. They matter only when a *scene* measures the camera direction itself (aim cones, `look_at`-driven triggers).
- **A `deltaX`/`deltaY` unit is not a fixed number of degrees (it is a mouse delta per frame): calibrate before trusting any relative pan.** Rates run from about 3 to 16°/s per unit of `deltaX` between machines, stable within a session across `camera_look` and `sweep_pointer`. Both return `cameraRotationEuler`: spend one throwaway pan measuring your own rate and size every later pan from it.
- **Reading small world-space text that is not a `TextShape`** (texture-baked boards) needs first person: at 1280×720 a board 10 m away is illegible, so stand 2-4 m from it, `set_camera_mode first_person`, `look_at` the text, and capture `--png`. (A `TextShape` is a state read: `get_entity_details`.)

## Free camera

- The free camera is the fastest way to inspect a scene: `set_camera_pose` places it at any absolute position, optionally aims it (`lookAt*`) and sets `fov`, entering free mode by itself. Repositioning while already free is instant (~200ms), so sweep a build cheaply (aerial plan view, each facade, interiors), capturing to disk between calls. `look_at` also works in free mode, and the camera stays put while the player moves. Entering free blends over ~2-3s (the tool waits and reports `settled`).
- **`walk` while the free camera is active moves relative to the free camera, not the avatar.** Call `set_camera_mode third_person` (or `first_person`) and confirm `get_player_state` → `camera.mode` before any `walk`.
- **On the user's own playtest window, ask them whether they can walk after free-camera use.** Seen once, cause unverified: leaving `free` left their keyboard movement dead until an Explorer restart, while `get_player_state` looked normal. An MCP `walk` proves nothing about device input.
- The free camera is a debug view, not what players see. Re-check framing, avatar occlusion and interaction reach from the real modes (`first_person` / `third_person` / `drone_view`).

## Close-range checks

Clipping, gaps and z-fighting within a few metres of a wall are unreliable in third person: the camera boom collides with nearby geometry and is pulled in, so two shots "from the same spot" differ.

- Park the avatar outside every proximity trigger of the object under test (a door that opens on approach, a teleport trigger `move_to` can cross).
- Inspect with `set_camera_pose`, computing the pose from the entity's world transform, yaw included: a hand-typed pose can land inside the wall.
- Re-list entity ids after every reload (`list_scene_entities`; they change) and look objects up by name.
- Take the retail-camera shot last, for what a player sees.

## Camera modes

- `set_camera_mode` respects scene locks: check `get_player_state` → `camera.modeChangeAllowed` first. `false` inside a `CameraModeArea` or scene virtual camera is correct behavior worth verifying, not a tool failure; the refusal names the `CameraModeArea` holding the lock (scene, base parcel, `crdtId`, forced mode, size), so it says which area to leave. `screenshot` works in any mode.
- **A scene-driven `VirtualCamera` leaves you no camera to turn**: `camera_look` does not rotate the scene's camera, and a `CameraModeArea` blocks the free camera. When a look-around check is needed in such a scene, add a debug hook to the scene itself (a key handler or a dev-only UI button) that rotates the game camera, and drive that with `press_input` or `ui_click`.

## Nametags

- `set_nametags visible:false` hides every avatar's nametag for clean screenshots. It writes the same switch as the player's nametag key (N), but sets it instead of toggling, so repeat calls are safe; the result's `previousVisible` is the state to restore.
- **Hidden nametags also hide scene `AvatarNametag` plates and stop new chat bubbles over avatars.** Keep nametags visible while testing either: a missing plate or bubble with nametags hidden is the setting, not a scene bug.
- Visible nametags still follow per-avatar rules: your own never shows in first person, and an `AvatarModifierArea` can hide names inside it.

## Precise navigation

- **Navigate by bumping colliders:** `look_at` a point past where you want to end up, `walk` with generous `seconds`, and let a blocking collider stop the player. `endPosition` lands ~0.38m (capsule radius) short of the collider face, a deterministic waypoint. Only a final leg through a gap with nothing beyond it needs a tight duration, or the player runs off-parcel.
- Locomotion speeds (flat ground) vary by client by ~20%: roughly `walk` ≈1.5 m/s, `jog` ≈7 m/s, `run` ≈8 m/s averaged over a 1.2 s leg, and about 2 / 10 / 12.5 m/s once ramped. Budget the ramped speeds beyond ~2 s: a 2 s run crosses ~25 m, more than a 16 m parcel.
- To stop at a point no collider stops you at, take one timed jog leg, read `endPosition`, then micro-correct with 0.5-1.2s `kind: "walk"` legs.
