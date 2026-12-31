# Command map: Unity Explorer MCP tool to dcl-one Explorer console line

The shared scene test scripts (the `sdk7-test-scenes` repository's `MCP_SHOWCASE.md` and the
scene READMEs) are written against the Unity Explorer's MCP tools. Each row gives the console
line that does the same on the dcl-one Explorer and the reply fields the script reads. Take the
line from the row, never from the tool's name: several tools map to one command with a flag, and
some have no line at all (the last table). An argument `camelCase` is `--kebab-case` unless the
row says otherwise. *Preview* marks a command that exists only while the client runs a scene in
preview.

## Seeing and state

| Unity tool | Console line | Reply fields the scripts read |
| --- | --- | --- |
| `screenshot {maxWidth, jpg, worldOnly}` | `/screenshot --max-width N --jpg --world-only` | JSON `image` (base64), `width`, `height`, `screen`, `parcel`, `blendWaitMs`, `caption` (the sizes, the parcel, any wait for a camera blend) |
| `capture_sequence {count, intervalSec, maxWidth}` | `/screenshot --count N --interval-seconds S --max-width N [--jpg] [--dir path]` | `directory`, `frames[]` with `path`, `tick`, `late`, `atSeconds`; never inline images. Native: files. Web: memory, read one with `/screenshot --frame <path>`. A reused `--dir` reports `staleFrames` and a `warning`: read only the listed paths |
| `get_player_state` | `/world_state`; `/camera_state`; `/movement_state` | `/world_state`: `inWorld`, position, `arrivals`, `keyboardClaimed`. `/camera_state` (no rotation): `level` and `levelInEffect` (`first_person`, `third_person`, `drone`), `blending`, `fov`, `override` (a scene's hold). `/movement_state`: velocities, grounded, height over the ground |
| `get_scene_state` | `/scene_loading_state` | `isReady`, `state` (`loading`, `starting`, `running`, `blocked`, `broken`, `failed`, `refused`, `none`), `blockedBy`, `sceneHash`, `playerParcel`, `outOfWorld`, `stage`; `unavailable` says why a field is null. Title, SDK version and tick: `/current_scene_state` |
| `get_scene_logs {limit, sinceSeq, severity, includeClient}` | `/scene_logs [count] [--since seq] [--severity level] [--client]` | header `latestSeq=N dropped=N source=scene` (`scene+client` with `--client`, ` omitted=N` when `count` left older lines out), then lines `<seq> [<time>] [scene] <level> <text>` or `[client:<target>]`; a text's further lines are indented four spaces. `count` is 20 by default, every line with `--since`. A scene line's time is the scene's clock, a client line's the engine's: order by `seq`. Scene lines are `info` or `error`, so `--severity error` reads every failure. With `--client`, a failure the engine reports about the scene reads twice, as `[scene] error` and `[client:scene_runner] error`: count it once |
| `get_reticle` | `/debug_pointer false` (*preview*; with no argument it also toggles an overlay) | `kind` (`scene_entity`, `ui`, `avatar`, `nothing`), `container`, `scene`, `mesh`, `inPlayerScene`, `hitPoint`, `playerDistance`, `cameraDistance`, `entries` (each with its `hoverText`, `enabled` and `tooFar`), `rayFromScreenCenter`, `aimedByCommand`, `ray`. A pure read: no hover, no press. A screen-space UI target has null `hitPoint`, distances and `inPlayerScene`. A neighbouring scene's entity has that scene's own id as `container`, `inPlayerScene:false` and every entry out of reach |
| `get_audio_state` | `/media_state` | the video players and audio streams, then `clips` (`clipCount` of them), one row per scene `AudioSource`: `entity`, `scene`, `clip`, what the scene asks (`requested`, `loop`), `playing` (its play has started; a queued play has not), `loadState` (`Loading`, `Loaded`, `Failed`) and `lastEvent` (the last `AudioEvent` state the scene was sent, such as `MS_READY`). The rows cover every loaded scene, the client's own included: filter by `scene`. `entity` reads `dcl_613v0` for SDK entity 613. The order is not by distance and changes between reads. The authored volume is in `/inspect_component <id> AudioSource`. Off every scene it still succeeds, with `scene:null` |
| `list_scene_entities` | `/scene_entities [Component]` | the live ids, filtered to those with the component (PascalCase) |
| `get_visible_entities` | `/entity_screen_position <id> [--bounds]` per id | `x`, `y` (pixels), `normalized`, `screen`; `null` behind the camera. Frustum only, no occlusion |
| `get_entity_details` (a board's text) | `/inspect_component <id> TextShape` (components: `/entity_components <id>`) | the component's fields (`text`) |
| `get_performance_stats` | `/performance_state` | frame-rate target and override, the latest snapshot |
| `get_scene_content_stats` | `/current_scene_content` | counts |

## Controlling the player and the camera

| Unity tool | Console line | Reply fields the scripts read |
| --- | --- | --- |
| `teleport {parcel, waitForReady}` | `/teleport x y [realm] --wait [--timeout-seconds S]` | `arrived`, `sceneReady`, `sceneHash`, `title`, `settled`, `sceneState`, `ticksWaited`, `renderedFrames`, `settleMs`, and `blocked` while the scene is held (`frozen`, `gltfs loading`); `settled:false` with a `warning` naming what it waited for. An empty parcel settles on landing with `sceneState:"none"`, and a parcel whose scene refuses the player with `sceneState:"refused"` |
| `move_to {x, y, z, lookAt}` | `/move_player_to x y z [duration] --camera-target x y z [--avatar-target x y z] --wait [--timeout-seconds S]` (*preview*) | `position`, `parcel`, `settled`, `settleMs`, `warning` (the move, the landing or the stillness). Settled means landed and still for 0.25 s, not the scene ready. The camera target is aimed from the feet |
| `set_camera_mode {mode}` | `/camera_mode first_person\|third_person\|drone` | `before`, `after`, `changed`, at once; the camera then blends (`/camera_state` `blending`). Refused with `cause.holder` `photo_mode`, or `scene` with the scene's `scene`, `sceneHash` and the `mode` it holds |
| `set_camera_pose {x, y, z, lookAt*, fov, timeoutSec}` | `/photo_mode --position x y z [--look-at x y z] [--fov F] [--timeout-seconds S]` | the photo mode state with `placed` (where it landed), `settled`, `settleMs`, `fov` (10 to 120 degrees); opens photo mode first. `--timeout-seconds` is 5 by default. Refused past 50 m from the player (`cause.limit` `reach`), while a scene holds the camera (`cause.holder` `scene`), out of world, or while another pose lands (`cause.holder` `photo_mode --position`). `/photo_mode off` hands the camera back |
| `camera_look {deltaX, deltaY, seconds}` | `/drag_at x1 y1 x2 y2 --normalized --button right --frames 60`, starting over the world, after a `/click_at x1 y1 --normalized` to park the cursor on its start (the jump there turns the camera too) | the drag's reply (the pointer table), which does not say how far the camera turned: the drag's length is in pixels, not `camera_look`'s unit, so read the turn from the scene and adjust (about 0.3 degrees a pixel in one run). Under 0.25 s from press to release it also toggles the camera lock |
| `send_chat` | `/chat nearby "<text>"` | |
| `reload_scene` | `/reload --current --wait` | `reloaded`, `settled`, `sceneState`, `ticksWaited`, `renderedFrames`, `hint`, `warning` |
| `trigger_emote` | `/emote <urn\|slot> [--loop] [--upper-body]` | |
| `walk {..., seconds, kind, jump, ignoreInputModifiers}` to a point | `/walk_player_to x y z [timeout-seconds] [--ignore-input-modifiers]` | `arrived at (x, y, z)`, or the failure `walk failed or timed out`; read the distance from `/world_state`. It walks through the movement controller without the forward input action, so the scene's `IA_FORWARD` stays where it was. A scene `InputModifier` that disables movement fails the walk; `--ignore-input-modifiers` (*preview*) walks through it and leaves the scene's modifier in place. A walk for a time at a gait is the keys instead (the last table) |

## The pointer and input

| Unity tool | Console line | Reply fields the scripts read |
| --- | --- | --- |
| `click_entity {entityId, button, eventType, timeoutSec}` | `/click_entity <id> [--bounds] [--button <action>] [--event click\|down\|up] [--timeout-frames N]` | `hit` (`entity`, `container`, `scene`, `playerDistance`, `cameraDistance`, or `null`), `entries`, `events[]` (`event`, `button`, `tick`), `diagnosis`. A hit on an avatar or on another scene's entity has `entity` and `container` 4294967295 |
| `hover_entity {entityId, seconds}` | `/hover_entity <id> [--bounds] [--frames N]`; `/hover_entity --clear` ends any aim | as the click; `--frames` at most 1800. Out of range, `diagnosis` is null: read `tooFar` in `entries` |
| `press_input {action, holdSeconds, entityId}` | `/click_entity <id> --button <action> --event down`, then `--event up`; with no entity, `/press_key <code> [--state down\|up]` | the click's reply. A `down` the entity does not answer is already released (`no PetDown came for the entity`), and its `up` fails with `no press is held`. While the press is held, the scene's own pointer ray follows the parked cursor, not the entity: park it on the target first |
| `click_at {x, y}` | `/click_at x y --normalized [--button left\|right\|middle]` | `x`, `y`, `normalized`, `button`, `screen`; on the web `input` (`trusted` or `synthetic`) |
| `ui_drag {fromX, fromY, toX, toY, durationFrames}` | `/drag_at x1 y1 x2 y2 --normalized [--frames N] [--button left\|right\|middle]` | `from`, `to` (pixels), `normalized`, `frames` (20 by default, 1 to 600), `button`, `screen`; on the web `input`. It replies once the release has been played. Always the real mouse, by position: there is no `path` option, and a drag that starts over the world goes to the world (an entity's `PetDrag`, or the camera) |
| `sweep_pointer {entityId, deltaX, deltaY, seconds}` | `/drag_at x1 y1 x2 y2 --normalized --frames 60`, starting on the entity | the drag's reply. It holds the press while the cursor sweeps, so a stroke is painted; the camera stays still where `sweep_pointer` turns it: say so in the report |

`--button` names: `pointer` (default), `primary`, `secondary`, `forward`, `backward`, `right`,
`left`, `jump`, `walk`, `action_3` to `action_6`, `modifier`. The scene gets them as
`IaPointer`, `IaJump`, ... in `events[].button`.

Diagnoses are resolved replies with `diagnosis` set, not failures: `blocked by entity <id>`
(another collider first), `entity not live`, `input held by the HUD`,
`no PetDown came for the entity`, `timed out waiting for target|hover|tick|release`. A press no
entity answers is played, then released after about a scene tick, and replies
`no PetDown came for the entity`: `entries` shows whether the entity has a `PetDown` entry for
the button, and whether it is `enabled` (`tooFar` past its distance).

## Tools with no console line

Run the step another way, or report it as not runnable on this client.

| Unity tool | What to do instead |
| --- | --- |
| `walk` for a time at a gait | `/press_key KeyW --state down`, wait, `/press_key KeyW --state up`, with `ShiftLeft` held to run or `ControlLeft` to walk (neither: jog), and `Space` held about 0.35 s to jump; or `/click_entity <id> --button forward --event down` and `up`, which also moves the avatar while the entity answers the press (logs its `PetDown`). These are the forward input action itself: a step that expects `IA_FORWARD` untouched needs `/walk_player_to`. They obey a scene's `InputModifier`: a step with `ignoreInputModifiers: true` is `/walk_player_to` to a point that far in the direction, with `--ignore-input-modifiers`. Read the result from `/world_state` |
| `look_at` | `/move_player_to` with `--camera-target` (*preview*); a photo mode pose for a view only |
| `ui_list`, `ui_click`, `ui_set_text`, `ui_scroll`, `ui_hover` | scene UI has no id-level command. Find the element in a `/screenshot` and press it with `/click_at`; type with `/press_key`, one key a command (further names are ignored without a word), and wait about 100 ms before `Enter`, or the submit can lose the last letter. Verify through the scene's log or a board, and say the step ran by position. The pointer is then the real mouse, so hovers follow a human's: an element's ancestors are entered too, a parked hover ends when the cursor moves, and a click after a hover reads `enter > down > up` with no extra leave. Steps that check those tools' own options (`force`, `leave` with nothing parked, argument refusals) do not apply: report them as not applicable |
| `ui_scroll` and its clamp | drag the scrollbar's thumb with `/drag_at`, or click its track with `/click_at`; the keys (`PageDown`, `ArrowDown`) do not scroll a scene list. `/scene_entities UiScrollResult` names the element, and `/inspect_component <id> UiScrollResult` reads `value`, a fraction from 0 to 1. A scroll into a clamp leaves `value` as it was |
| `get_reticle`'s `cursor` pixel | `/debug_pointer` reports no cursor pixel. Check the consistency the other way round: `/click_at` at an entity's `/entity_screen_position`, then `/debug_pointer false` must name that entity |

## Differences by design

Where a script expects Unity's behaviour, the dcl-one client answers differently on purpose. Report
the difference as a finding and keep the dcl-one behaviour:

- The world pointer commands aim at an entity by id, never at a world point. A ray that reaches
  another collider first is the diagnosis `blocked by entity <id>`, with no press on the target.
- `/camera_mode` has no free mode. The free view is photo mode's camera: a pose lands without a
  blend, goes through walls, stays within 50 m of the player and is not what a player sees.
- `drone` is a zoom level here: scenes see it as third person.
- `warning` is absent rather than `null` when there is none.
- A drag that starts over the world reaches the world, as a person's does: it can press an entity,
  paint or turn the camera, where `ui_drag` drags scene UI only.
- A capture sequence on the web stays in the engine's memory (`/screenshot --frame` reads a frame).
- Commands run one at a time on one transport, so a second capture overlapping a running one
  needs a second transport to provoke.
