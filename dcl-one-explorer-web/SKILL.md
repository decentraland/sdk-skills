---
name: dcl-one-explorer-web
description: "Drive a running dcl-one Explorer (the Bevy-based Decentraland client, desktop or web) through its console to screenshot, move, click and debug an SDK7 scene in-world. Use when the user wants a scene tested in dcl-one, names the Bevy Explorer or its console, or gives an automation token or port. For the Unity Explorer's MCP server use unity-explorer-mcp."
---

# dcl-one Explorer console

The dcl-one Explorer has no MCP server. Its agent surface is the in-game console, which every
build answers from outside the process. The user runs the client. The scene code itself comes
from the SDK7 topic skills (`sdk-scenes` is the entry point).

## Reach the console

**Desktop or headless client** (the normal case): started with `--automation-token <token>` (or
`DCL_AUTOMATION_TOKEN`; `--automation-port`, default 15702), it serves JSON-RPC on
`http://127.0.0.1:<port>/`. [`scripts/console.sh`](scripts/console.sh) runs one line and waits for
its reply. `console.sh '/world_state'` prints the output and exits non-zero on `ok:false`.
`console.sh --image out.jpg '/screenshot --max-width 640 --jpg'` writes the frame to disk and
prints the caption. Set `DCL_AUTOMATION_TOKEN`, and `DCL_AUTOMATION_PORT` when it is not 15702. A
connection refused means no client runs with the loopback console. Name the flag to the user and
stop there, offering the drive harness below when the dcl-one repository is present. The headless
client has only the state commands that need no window.

**Web client**: the app frame exposes `window.engine_console_command(line)`, a promise that rejects
on failure. Reach it through a browser you already drive (a DevTools session, a browser MCP tool).
Without a DevTools client, `/press_key`, `/click_at` and `/drag_at` are synthetic (`"input": "synthetic"` in the
reply). The world pointer commands write engine input on every platform and need no DevTools client.

**Drive harness** (the dcl-one repository, no client running): in `apps/bevy-explorer/e2e`,
`pnpm run drive --scene <scene dir> --position x,y < commands.txt` serves a built scene on a
loopback realm, boots a guest web client there and runs each stdin line in turn (blank and `#`
lines skipped). stdout gets one JSON line per command, `{"line", "ok", "reply", "ms"}`, and a
failed command does not stop the run. When stdin closes it writes `final.png` and `replies.jsonl`
to `report/drive`. It takes no wait lines: to pace a script, feed stdin from a script that reads
each reply before writing the next line. On macOS the tool stays up when a FIFO on its stdin
closes, and an interrupt keeps no report: keep its stdout, take the last `/screenshot` yourself,
then send SIGINT.
Before a run, check two things. `/help` must list `/move_player_to` if the script needs the
preview-only commands below: dcl-one's `main` boots a plain guest without them (seen at
`bcbf674133`). And `screen` in a first reply must be the size you expect: Chrome opens on
whichever display is active, a narrow one shrinks the window and moves scene UI, and
`CHROME_EXTRA_ARGS=--window-position=x,y` picks the display.
Its README has the prerequisites. It is the only path that needs a build.

## The catalogue is the running client

`/help` lists every command with a line each. `/help /<command>` prints its full argument help.
Read that help before the first call of a command, and take argument names from it. A command the
help does not list is not in this build. [`reference/commands.md`](reference/commands.md) is **the
map**: each Unity Explorer MCP tool (which the shared `sdk7-test-scenes` scripts use) to its
console line, with the reply fields the help does not show, and the tools that have no line.

Some commands are **preview-only**: `/move_player_to`, `/debug_pointer`, `/jump`, `/speed` and the
debug dumps. They exist only when the client runs a scene in preview (a local scene server).

## The wire

- A line splits on whitespace. A double-quoted run is one argument (`/chat nearby "two words"`).
  Inside quotes, `\"` and `\\` escape, and a single quote is an ordinary character.
- A failed command is `ok:false` on the loopback and a rejected promise on the web. The text
  carries no marker. A command that could not start is **refused**: JSON `{"refused": "<reason>",
  "cause": {...}}`, the cause naming what stood in the way (a scene holding the camera, photo
  mode, the command already holding a channel). A command that did what was asked but may surprise
  you adds `warning`.
- Commands with `--wait` or `--timeout-seconds` wait for their own effect and reply what they
  observed. A timeout reply has `settled:false` and a `warning` naming what it waited for. The
  world pointer commands count frames instead (`--timeout-frames`).
- `/click_at` takes logical pixels until you pass `--normalized` (0 to 1 from the top left). Every
  reply with a screen position carries `screen` `{width, height, scale}`. A screenshot has `scale`
  times the logical pixels.
- SDK entity ids are the only id space: `/scene_entities` lists them, and the pointer replies name
  them as `container` (the entity that owns the collider).
- `/screenshot` without options is raw base64 PNG at full size. Pass `--max-width` and `--jpg`, and
  write it to disk with `console.sh --image`.
- Positions in pose arguments (`/move_player_to`, `/photo_mode --position`) are Decentraland world
  coordinates, the scene's axes.

## The loop

1. **Arrive**: `/teleport <x> <y> --wait` (a realm url as the third argument when needed). Done
   when `arrived`, `sceneReady` and `settled` are true and `/scene_loading_state` answers
   `isReady:true`. Keep its `sceneHash`.
2. **Baseline**: `/scene_logs 50`, and keep the header's `latestSeq` as your **cursor**. Later reads
   pass `--since <cursor>`, so you see only new lines. `--client` adds the engine's warnings and
   errors (`[client:<target>]`), and `--severity error` keeps every failure. A scene's `[INIT]`
   lines name the ids of its boards and targets.
3. **See**: give the scene about 15 s after arrival before the first screenshot that must show it
   drawn. `/scene_entities [Component]` lists the ids (`/scene_entities GltfContainer`,
   `/scene_entities TextShape`). `/entity_screen_position <id> --bounds` says whether and where one
   is on screen (`null` behind the camera).
4. **Act** with the command the map names, one at a time.
5. **Verify on two channels**: the command's reply (`hit.container`, `events` with their ticks) and
   the scene's own word (a board's text through `/inspect_component <id> TextShape`, or a log line
   since your cursor). A step is verified when both channels agree. Report a non-deterministic
   value as observed.
6. **Report** what each step showed, quoting the reply fields and the log lines. A difference from
   the expected behaviour is a finding for the user. A new engine defect goes through the
   `report-sdk-issue` skill before any workaround.

## What the help does not tell you

- **Read a pointer outcome from `diagnosis`.** `/click_entity` and `/hover_entity` resolve with
  `diagnosis` set when the aim was blocked, the entity is not live, the HUD holds the input, the
  press brought no `PetDown` or a stage timed out. That is an answer, not a failure: quote it. A
  hover out of range has `diagnosis:null`: read `tooFar` in `entries` and the empty `events`.
- **One pointer command at a time.** Another is refused while one runs, and while an
  `--event down` press is held: release it with `/click_entity <id> --event up` or
  `/hover_entity --clear`. One capture runs at a time too, and a second is refused naming the
  `holder`. The mouse takes turns the same way: while a `/drag_at` runs, `/click_at`, `/hud_click`,
  `/hud_fill` and another drag are refused with `cause.holder` `drag_at` (on the web each of the
  four holds the mouse while it runs; on the desktop a drag and the pointer commands refuse each
  other too). Retry once the holder has replied.
- **Aim from first person.** In third person, near targets and the avatar itself get in the way of
  world aims. `/camera_mode first_person` before aiming at targets closer than a few metres, and
  `/camera_mode third_person` after. A scene's camera mode area or virtual camera refuses the
  change with `cause.holder` `scene`.
- **Sweep a build from photo mode.** `/photo_mode --position x y z --look-at x y z [--fov F]` opens
  photo mode and places its camera anywhere within 50 m of the player, replying once it is there
  (`placed`, `settled`). An aerial plan, each facade and an interior are a pose and a
  `/screenshot` each, with no walking. It is a debug view: `/photo_mode off` before pointer work,
  before any screenshot that stands for what a player sees, and before you finish.
- **`/move_player_to --wait` settles on the player, not the scene.** It replies once the player
  has landed and stood still. Arrival at a scene that may still be loading is `/teleport --wait`.
  `--camera-target` aims the camera from the player's feet, so a near target sits below the screen
  centre: aim about 1.5 m lower than the target to centre it before a `/click_at 0.5 0.5`.
- **`/click_entity --button` takes any scene input action**, lowercase without `IA_` (`primary`,
  `jump`, `action_3`). The avatar reads the same bindings, so `forward`, `left`, `jump` and the
  rest also move it, under `--event down` until the `up`. `walk` is the walk key: a tap of it
  toggles walking.
- **`/camera_state` has no rotation.** Read yaw and pitch from the scene (a board that shows them)
  or from a photo mode pose, whose pitch looks down positive.
- **`/debug_pointer false`** (preview) reads what the pointer targets now without pressing
  anything: `kind`, `container`, `inPlayerScene`, the distances, `entries` and the `ray`. Use it
  to tell why a click landed elsewhere. Pass `false`: with no argument it also toggles an overlay
  that then shows in every screenshot.
- **A press no entity answers is released after about a scene tick**, under `--event down` too,
  with the diagnosis `no PetDown came for the entity`. `entries` says why: no `PetDown` entry for
  the pressed button, or one that is not `enabled` (`tooFar` past its distance). A movement
  button moves the avatar only that long, and an unanswered `walk` press is a tap that leaves
  walking toggled.
- **`/drag_at` is a person's drag between two screen positions**: scene UI gets the press on one
  element and the release on another, and an entity gets `PetDrag`, on a `synthetic` web drag
  too. A right-button drag that starts over the world turns the camera: give it `--frames 60` or
  more, as a release within 0.25 s of the press also toggles the camera lock, and the camera
  then follows the mouse until the next tap. Park the cursor on the drag's start with `/click_at`
  first: the camera also turns by the cursor's jump there, which can reverse the turn. With the
  left-drag camera setting on, a left drag over the world pans the camera as well
  (`/left_drag_state` reads the setting).
- **`/click_at` parks the system cursor.** After it, the scene's pointer ray and hover follow that
  pixel, and a world `/click_entity` is refused as `blocked by entity <id>` when the parked cursor
  rests on scene UI (the id is the UI element's). Park it on the sky or the ground with another
  `/click_at` first. It moves and presses in the same frame, so the previous element's hover
  leave lands on the press's tick. The ray a scene reads itself (`PrimaryPointerInfo`) follows the
  parked cursor too, even while a `/click_entity --event down` is held: park on the target before
  a held press that the scene tracks. Parking is a real click, so the scene gets its press.
- **The web page's HUD covers part of the window** and is not in `/screenshot` (at 1600x813, the
  lower left). Over it `/debug_pointer false` reads `kind:"nothing"` with `ray:null`; a click
  there gives the HUD the keyboard (`/world_state` `keyboardClaimed:true`, then
  `input held by the HUD` from the pointer commands). Escape does not release it; a `/click_at`
  on the world does. Before trusting a by-position click on scene UI, park the cursor there and
  check `/debug_pointer false` reads `kind:"ui"`. Give the click a moment: a read a few
  milliseconds after it can still answer `nothing`.
- **A preview shows a `[ Preview Mode ]` panel** over the right edge of the window. Click its
  Dismiss button before pressing scene UI there.
- **Gaits and jumps by key**: hold `ShiftLeft` with a movement key to run and `ControlLeft` to
  walk; neither is a jog. A jump while moving needs `Space` held for about 0.35 s
  (`--state down`, then `up`): a one-shot press then sends `IA_JUMP` without lifting the
  avatar. Standing still, a one-shot press jumps.
- **Known engine gaps**: name them in the report as known and move on. A hover leave is written
  for an entity that was never entered. A controlled `UiInput` keeps the typed text after the
  scene resets its `value`. On the web the scene's `PointerLock` drops as soon as the platform
  reports the cursor unlocked.
