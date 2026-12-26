# Footage for videos: where the pictures come from

The footage ladder for every video the kit cuts (footage posts, Shorts, trailers). Rungs 1 and 2 are both real gameplay, picked per moment and often combined in one cut; rungs 3 and 4 only cover what no recording shows. **Say in the report which rung each shot used.** Choosing moments and pacing: `{baseDir}/references/cutting-footage.md`. Editing, rendering, verifying: `{baseDir}/references/video-posts.md`.

| Rung | Source | Good for |
|---|---|---|
| 1 | Real playthroughs: recordings that already exist, or a session the creator plays for the video, indexed with `footage_index.py` | the game as players meet it: pacing, other players, hand-played controls |
| 2 | Takes the agent records from the Explorer with `capture_play.py` (`--screen` for smooth motion) | a mechanic, scripted event or dialogue on demand; retakes, close-ups, native vertical |
| 3 | Blender clips of the scene's own models (`render_shots.py -- clip`) | mood and establishing shots; nothing animates inside them |
| 4 | The kit's own stills with slow camera motion | always available; a teaser, not footage |

### Creator session or agent takes

Mine recordings that already exist first: they cost nothing. For the moments still missing, offer both with these trade-offs and let the creator choose:

| | The creator plays and records (rung 1) | The agent records takes (rung 2) |
|---|---|---|
| Strengths | real pacing, decisions and mistakes; real players and multiplayer moments (races, crowds, trades); complex controls (flight, aiming, combat) played by hand; nothing to script | smooth native frame rate with `--screen`; repeatable, retaken by name; the exact moment, angle (`ex.camera_pose`) and vertical framing on demand; the creator's time stays free |
| Costs | the creator's time; a planned moment may never happen in the session | scripted input can look stiff; continuous fine control and enemy positions are hard to drive; one player unless test accounts or a second client join |

A common split: the creator plays a few rounds with friends for the social and hand-flown shots, the agent takes the specific mechanics, close-ups and vertical takes the session missed. When the creator picks one source, it carries the cut.

## Before the first take

- **Look at the avatar.** Take one screenshot with the player in frame and read it: the wearables (an aura, a glowing effect, a loud outfit, a costume from another game), the nameplate, any emote still playing. If it does not belong in this game's footage, **stop and ask the creator whether they want to change wearables before the next shot**: say what you saw, suggest the plainest fitting look, and wait for the answer. The avatar is in every third-person frame and the Explorer cannot swap outfits for you. Ask once per session, unless they change the avatar. A creator may wave it through for a test: then record as is.
- **Write nothing under the scene folder while the Explorer is up.** The dev server restarts the scene on any change there, `promote/` included (`.dclignore` does not stop the watcher), and a restart mid-take brings the title card back and locks the player.
  - Raw recordings, frames and clips go to `$CAPTURE_OUT` (default `<scene>/../capture/`); copy the clips into `promote/footage/` once all takes are done; edit `takes.py` in a scratch copy.
  - A restart also resets session progress and re-arms once-per-session events (apparitions, cutscenes), which is how to retake one.
- **Hide the platform UI** (next section).

## Hide the platform UI before recording

Trailers and footage posts show the game, not Decentraland's interface. **Record with the Explorer's UI hidden by default**: cropping it out later costs resolution, and a 9:16 cut crops again. Keys, with the Explorer window focused:

| Key | What it hides | Use it for |
|---|---|---|
| **U** once | the Explorer's own UI: left nav bar, chat box and "Press Enter to chat", minimap and location panel, side panels. The scene's UI stays. | the default: the game's HUD (score, timer, orders) helps explain the game |
| **U** twice | the scene's UI too: everything | mood and establishing shots, key-art plates, the Foundation's clean screenshot |
| **U** a third time | nothing: all UI returns | after the session |
| **N** | every avatar's nametag, the player's own included | any take where a nametag would sit over the action; the clean screenshot with other players in it |

- The first two U presses show a notice for about 3 s ("Press U to hide the scene UI" / "… to show the UI again"). Start the take after it fades, or trim it.
- **Enter** (it opens chat) and the shortcuts for the map, backpack, camera reel, settings, controls, communities and main menu bring all the UI back. Press U again before the next take.
- **Creator's own recordings**: they press U and N first (the shot list's first tip says so). Footage that already shows the UI gets cropped in the edit (`cutting-footage.md` > Platform UI in old footage).

**Agent takes: hide it yourself; ask the creator only for what no tool, flag or setting does.**

- **UI**: launch the client directly with `--disable-hud` (the command: `{baseDir}/references/screen-recording-macos.md`, step 3, from **Server** to **Launch**; frame bursts need nothing else from that file). Decentraland's interface is hidden from startup with no notice and the scene's UI stays, as after one U press. Creator Hub's `launch_preview` passes no client flags. No MCP tool presses Explorer shortcuts such as U (`press_input` reaches the scene's input actions). After `--disable-hud` the U cycle starts from all-visible: the next U only hides the Explorer's UI again, the one after it the game's UI.
- **LOCAL TOOLS**: this local-scene panel stays (it is not in `ui_list`). Collapse it with a zero-length `ui_drag` on its chevron (about x 0.986, y 0.022 of the screen); the edit crops the small pill it leaves. The collapsed state persists across launches, so screenshot that corner before clicking: a click on the collapsed pill expands it again.
- **Nametags**: `capture_play.py` `take` and `still` call the Explorer MCP's `set_nametags visible:false` and put back `previousVisible` when the run ends, since the client keeps the setting. `--nametags` keeps them, for a shot of the scene's `AvatarNametag` plates or chat bubbles: hidden nametags take both down. Driving the Explorer by hand, call `set_nametags` the same way and restore `previousVisible` (**unity-explorer-mcp**, `reference/camera-and-movement.md` > Nametags). An Explorer without the tool (no `set_nametags` in `tools/list`) makes the script print a note: then ask the creator to press N.
- Frame bursts and `still` are world-only already (no UI of either kind). To keep the game's HUD in a still without the platform UI: one U press, then `still --hud`.

## Rung 1: real playthroughs

**Before capturing anything, ask for the footage inventory and mine it**: the creator's own sessions in `promote/footage/`, playtest recordings, earlier capture sessions (`$CAPTURE_OUT`), clips or streams of real players (**only with that player's permission**). One recorded visit of about 13 minutes can carry a whole 30-second cut. For a new session, give the creator the shot list. Captures from QuickTime, OBS, or the phone (`adb shell screenrecord`, `scrcpy --record`) all work.

1. **Index** before cutting: copy `{baseDir}/scripts/footage_index.py` to `promote/tools/` and run `python3 promote/tools/footage_index.py [<other folders>]` (not while the scene's Explorer preview is up: it writes `promote/footage/_index/`, or pass `--out` outside the scene).
2. `INDEX.md` lists every recording (size, shape, length, fps, date) with contact sheets of one timestamped frame per second, and a notes column kept across re-runs: note there what each recording shows and which moments are first-session. Pick `trimStart` from a sheet's timestamp; re-run after adding recordings (unchanged files are kept).
3. **Screen the chosen windows at 1 frame per second** for what must stay out: spoilers, other players' names, chat or avatars unless they consented, any personal details, and anything the post's rules exclude.
4. Phone captures are wider than 16:9: `objectFit: cover` crops the sides, so check the subject is still in frame.

## Rung 2: record takes from the Explorer

`promote/tools/capture_play.py` drives a scene preview that runs with the Explorer MCP server on (`npm run start -- --mcp --skip-auth-screen true`). Follow **unity-explorer-mcp**'s intent and launch gates before starting or touching an Explorer. The script talks to that server over plain HTTP (`http://127.0.0.1:8123/unity-explorer-mcp`), so it works whether or not the `mcp__explorer__*` tools are bound in the session.

1. Copy `{baseDir}/scripts/capture_play.py` and `{baseDir}/scripts/takes.example.py` (as `takes.py`) into `promote/tools/`, and rewrite `takes.py` from the scene's source (trigger rectangles, NPC spots, input actions, debug keys). A take moves the player (`move_to` teleports between shots, `walk` for anything on camera, `press_input` for the scene's actions) and wraps the stretch to record in `with rec.take("name"):`.
2. `python3 promote/tools/capture_play.py probe` (scene ready, player state, frames per second), then `… take <name>`.
3. **Read a contact sheet of every take before cutting** (`ffmpeg … -vf "fps=1,scale=480:-1,tile=5x4"`), and check the player actually moved (`ex.pos()` before and after): a locked player records a static shot without any error.

Both frame sources end as the same `$CAPTURE_OUT/<take>.mp4` (1920×1080, constant 30 fps, H.264, no audio unless `--audio-device` is given):

- **Screen recording, preferred** (`take … --screen --display N`, macOS): smooth motion at the display's own rate. **Read `{baseDir}/references/screen-recording-macos.md` first**: the permission check, privacy, and launching and placing the window. On Windows or Linux the creator records with OBS while the script drives the takes. **Privacy, on every OS:** first ask the creator to turn on Do Not Disturb and move chats, mail and private windows off the recorded display. It records whatever UI is up, so hide it first.
- **Frame bursts, when screen recording is unavailable** (`take …` without `--screen`): 12–14 frames/s at 1920 wide on Apple Silicon, world-only (no HUD, no letterbox bars), real-time but stepped motion (`assemble … --smooth` interpolates, better for pans than for cuts). `Recorder(ex, world_only=False)` in your own driver keeps the game's HUD (combo, fuel, timer, pickup toasts), which suits an ad.

### Driving the player

- `walk` is camera-relative. Under a fixed SDK camera forward is the camera's yaw (north-east at yaw 45°), so measure one leg against `get_player_state` first. `look_at` is refused under a scene camera; `move_to` with `lookAt*` still turns the avatar, and scenes usually aim attacks where the avatar faces or last walked (a 0.12 s `walk` nudge re-aims).
- `press_input` aimed at an empty world point (`x/y/z`, nothing clickable there) reaches the scene root: that is how global inputs go in (slash, dash, E, the title-card click, the scene's debug keys).
- **Hold, don't tap.** Scenes poll `inputSystem.isPressed`, so `press_input` needs `holdSeconds` ≥ 0.3; a 0 s tap can miss the action. An action held while moving (a thruster on the primary button) is one hold for the whole `walk`.
- **Run inputs in parallel threads** over the HTTP endpoint: `walk`, the held `press_input`, `camera_look` and the recorder each in its own thread, joined at the end. `camera_look` during a walk curves the path into an orbit shot; under a free-camera pose it turns that camera instead, so keep the two apart.
- **Pick the input cadence from the mechanic's own windows in the source** (a parry that accepts any bolt within 2 m of a swing needs a swing every 0.35 s; a dialogue needs one click per line).
- A scene's own cheats and skips are fair game for reaching a moment (one-hit kills, "break the next seal"), but keep their overlay out of the frames.
- **Dev overlays draw into world-only captures** (debug shapes, hit labels), and scenes often ship with one on by default. Turn it off before recording and toggle it back only for a skip key. A dev-only blocker with no toggle (a debug overlay, 20 s dev rounds): patch that line before the Explorer starts, mark it `// TEMP capture`, and revert after capture; leave the scene's dev flag alone, since it may gate more (a webhook, for example).

### Taking a specific mechanic

- **Cheap**: scripted events and cutscenes (walk into the trigger, wait), dialogues (E, then a click per line), a player walking (the trailer's "people in motion"), a parry on a telegraphed projectile (keep swinging while it arrives). **Hard**: fast-moving targets (airborne enemies, a boss phase). If a take still fails, use a Blender clip and say so in the README.
- **Find targets live**: `list_scene_entities` with its `filter` (match the label, such as the model path), then `get_entity_details` and parse `SDKTransform` Position and Rotation. Drop pooled entities parked at a hidden spot by their position. Aim through a ring along its rotated local Z. Aim low when the mechanic lifts the player (with thrust tilted 15° up, aiming 8 m below the target hit and 3 m below missed).
- **Confirm each take in the scene log**: read `get_scene_logs` from the sequence number before the take for the scene's own `console.log` or event line of that exact event (passing a ring on the way can look like success), and retry under a new name (`<take>-try<n>`) until it shows; keep only confirmed takes. Expect one hit in one to four tries.
- **Scout the look first**: `capture_sequence` bursts at a few heights and angles, and choose frame 0's from them. Low shots between walls can read dark, and very high ones open on blank sky.
- Long fight takes are raw material, not kit files: record two minutes, pick the window from the sheet, trim it into `promote/footage/` (`ffmpeg -ss <s> -t <len> -i take.mp4 -c:v libx264 -crf 18 …`) and keep the raw take outside the kit.

### Vertical and close-ups

Choose per shot: native vertical for the hook and close-ups, a crop for fast motion.

- **Crop**: `--vertical` encodes every clip 1080×1920. It centre-crops the 1080p take and enlarges it about 1.8×: with `--screen` the motion stays smooth, but the picture is soft.
- **Native vertical** (no crop, full sharpness): record frames, not `--screen`, from an Explorer whose window renders 1080×1920 (18–20 frames/s on Apple Silicon).
  - The window flags do not survive `npm run start -- … -- --windowed-mode --resolution …` (the Explorer drops both from the deep link), so serve the scene with `npm run start -- --no-client` and launch the client directly with `--windowed-mode --resolution 1080x1920` (the command is in `capture_play.py`'s header).
  - `--resolution` is in rendered pixels and the window must fit its display: a Retina laptop display fits 1080×1920, a 1920×1080 monitor clamps it to 1080×810. The window opens on the display it last used, so check the size `probe` prints before recording.
  - Afterwards the Explorer remembers that window size: reset it, or the next normal launch opens small (`defaults write com.Decentraland.Explorer "Screenmanager Resolution Width" -int 1920`, and `Height` `1080`).
- **Close-ups**: `ex.camera_pose(x, y, z, look=…, fov=40)` gives a tighter free camera (its default is 60; the Explorer keeps the last fov for every later pose that omits it, so the helper always sends one). End that take with `ex.back_to_player()`.
- **Nameplates in frames**: with nametags hidden there should be none (not yet measured: read the frame). With nametags on, the avatar's nameplate stays in third-person frames (crop or `zoom` it out in the edit when it matters) and is not drawn under a free-camera pose.

## Rung 3: Blender clips of the scene's own models

1. `$B -b -P promote/tools/render_shots.py -- clip preview <shot>` (`$B` is the Blender binary, `renders-and-images.md`; 640×360, writes `images/preview/<shot>_clip.mp4`). Read two frames of it (`ffmpeg -i … -vf "select='eq(n\,0)+eq(n\,179)',tile=2x1" -vsync 0 check.png`).
2. `-- clip <shot>` → `promote/clips/<shot>.mp4` (1920×1080, `CLIP_SECONDS` = 6 s, EEVEE).

The move is a slow push-in with a 4° orbit by default; set `CLIP_MOVES['<shot>'] = dict(orbit=…, dolly=…, rise=…)` for something else (`dolly` is a fraction of the camera distance, negative = closer). It reuses the `SHOTS` functions and lighting. On Apple Silicon a 6 s 1080p clip takes 2–3 minutes and the preview 40–130 s. For a longer shot use `rate: 0.85` (slow motion) in the edit. Nothing animates inside the shot (no avatars, no particles, no tweens), so these suit mood, establishing and "the place" shots, not the mechanic itself.

## Rung 4: the kit's own stills with slow camera motion

`images/screens/`, `images/renders/`, `images/keyart/`, `images/social/` quote cards. Prefer in-world stills (`capture_play.py still`): they are real frames of the game. Say plainly in the report that this is a teaser, not footage, and that the footage note remains open.
