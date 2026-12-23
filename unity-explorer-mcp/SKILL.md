---
name: unity-explorer-mcp
description: "Set up, launch and drive a Decentraland Explorer through its MCP automation server to build and test a local SDK7 scene in-world: screenshot, walk, click and debug the running scene. Use when the user asks to see, test, run, verify, walk through, screenshot, or debug a scene in-world (that means the Desktop Explorer: a harness browser pane, `preview_start` or a web preview cannot drive it); when they name the Explorer or its MCP server; when they want the Explorer MCP installed, set up or connected; whenever an `explorer` MCP tool (`mcp__explorer__*` in Claude Code) is available; and whenever the `explorer` MCP server failed to connect or was never set up at all — ConnectionRefused, or no such server, only means the Explorer is not running yet, which is this skill's normal starting point, not a reason to skip it."
---

# Unity Explorer MCP Scene Iteration

**A failed or missing `explorer` MCP connection is the expected starting state, not a blocker.** The MCP server lives *inside* the Explorer process, so `ConnectionRefused` or no `explorer` server at all only means the Explorer is not running yet: continue into the intent gate below; Setup launches it and binds the tools. Once bound, the tools are the authoritative catalog: load each tool's schema before its first call rather than guessing argument names (the schema says `primary`, not `IA_PRIMARY`).

**Any MCP client that speaks Streamable HTTP works.** Claude Code prefixes tool names (`mcp__explorer__get_scene_state`); other clients show the bare name or their own prefix.

**Coming in through the Creator Hub MCP** (`mcp__creator-hub__*` tools connected; skill **creator-hub-mcp**)? Its `launch_preview` starts the Explorer and re-publishes the runtime tools as `explorer_<name>`. Skip **Setup** entirely, and read [`reference/creator-hub-path.md`](reference/creator-hub-path.md) before `launch_preview`: the pre-launch process check, and what to call when `explorer_<name>` never shows up in your client.

**Read before:**

| Before you… | Read |
|---|---|
| `set_camera_mode`, `set_camera_pose`, `camera_look` or `set_nametags`, framing a shot, or a precise `walk` | [`reference/camera-and-movement.md`](reference/camera-and-movement.md) (check `camera.modeChangeAllowed` first) |
| any click, hover, `press_input`, `ui_*` call, or judging a sound cue | [`reference/interaction.md`](reference/interaction.md) (two id spaces) |
| adding, removing or renaming files under `assets/`, or placing, downloading, converting or exporting a model | [`reference/assets.md`](reference/assets.md) (the watcher reloads once per file) |
| tuning emissives/bloom, UI overlays, skybox time or thin geometry; a burst capture | [`reference/visuals.md`](reference/visuals.md) |
| answering a limits, frame-rate or what-to-optimize question | [`reference/performance-debugging.md`](reference/performance-debugging.md) |
| counting, killing or relaunching Explorer processes; a crash, scene drop, off-parcel player, lost connection or wedged client | [`reference/recovery.md`](reference/recovery.md) (bracketed `pgrep`; the watchdog's command line also contains the Explorer path) |

## Gates

At a **gate** you ask, call no tool after asking, and let the user answer. It opens only on their reply: never on your own judgment, never on their silence, never because a workaround is available. **Running as a subagent, you cannot open a gate at all**: stop and report the pending decision to your caller with your recommendation. The gates, in order: the **skills-install gate** and **restart gate** (below), the **intent gate** (pre-flight), the **launch/kill gate** (Setup step 1), and the **bind gate** (Setup step 2).

## Load the SDK skills (before anything, either way)

This skill only covers driving the Explorer; the SDK7 API knowledge lives in the other topic skills of `decentraland/sdk-skills` (entry point `sdk-scenes`). You need them whether or not the Explorer ends up in play.

Load them: session skills first, then the scene-local and global skills folders (`.claude/skills/`, `~/.claude/skills/`, `.agents/skills/`). An installed `SKILL.md` can be read straight from disk. Done when you can **name the topic skills available to you**. If they are not installed, **skills-install gate**: offer to install the rest of the package. Recommend it. On yes, ask at which level, scene-local or global, and run the matching command:

```bash
npx skills add decentraland/sdk-skills --all       # scene-local (run inside the scene folder)
npx skills add decentraland/sdk-skills --all -g    # global (user-level)
```

A fresh install does not load by name until the next session, and only the user can restart. **Restart gate**: restart now, or continue without (you can still read the files from disk)? Recommend restarting.

Declining either gate is fine. Until the skills load, the **stale memory** rule under the iteration loop governs every SDK7 API you write.

## Intent gate (pre-flight, do this first)

This skill is often loaded when the user never asked for it, since the mere presence of an `mcp__explorer__*` tool triggers it. Before probing for a server, launching the Explorer, or editing the scene, confirm: *"Do you want to build/test this scene against a running Decentraland Explorer via the Unity Explorer MCP server? This will launch/connect to the Explorer and iterate in-world."*

- **YES** — continue to Setup below.
- **NO** — run no setup, launch, or MCP step from this skill. Work on the scene without the Explorer, and let the user re-invoke this skill later.

## Setup (once per session)

1. **Probe for an already-running MCP server, then start the scene.** Harness first: if `mcp__explorer__*` tools are available in the session, call `get_scene_state` — an answer means the server is up. Fall back to curl **only if the tools are absent**:

   ```bash
   curl -s -m 2 http://127.0.0.1:8123/unity-explorer-mcp -X POST \
     -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
     -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}'
   ```

   The Creator Hub's **Play** button with **Enable MCP Server** ticked launches this same server as the CLI does, and is a valid answer wherever a launch is needed below ("Launch flags and errors" in [`reference/setup.md`](reference/setup.md)).

   **Server found** (tool answer or `serverInfo` result) — **launch/kill gate**: use the already-running Explorer, or start the scene from scratch with the MCP flag?
   - *Use it*: launch nothing. If port 8000 isn't serving the target scene folder (`lsof -nP -i :8000 -sTCP:LISTEN`, then check the PID's cwd), kill whatever holds it and run `npm run start -- --no-client`. Skip step 2 if the tools are already available.
   - *From scratch*: same gate, follow-up question, before touching anything — kill the previously-running scene server, or keep it and run a second stack alongside?
     - *Kill it*: kill the port-8000 dev server, have the user close the running Explorer client, then continue below. When your harness refuses to stop the Explorer, ask the user to quit it (Cmd+Q) and wait until the process is gone before relaunching. Never start a second Explorer on the same ports to get around it: the old one keeps the MCP port and shows the old build. A deliberate second stack on its own ports is the *Keep it* path.
     - *Keep it*: leave it and its Explorer untouched and start a second stack on its own ports — see "Running a second stack" in [`reference/setup.md`](reference/setup.md).

   **No server found** — serve the scene and launch the Explorer in one command from the scene folder (keep it running in the background; if something else already holds port 8000, apply the same kill-or-keep question and port overrides as above):

   ```bash
   npm install && npm run start -- --mcp --skip-auth-screen true
   ```

   This serves the scene at `http://127.0.0.1:8000`, launches the installed client against it with the MCP server on port 8123, and hot-reloads the scene whenever a source file changes. Port overrides, the other launch flags, and the two launch errors (`--mcp` rejected as an unknown option; "Please download & install the Decentraland Desktop Client") are under "Launch flags and errors" in [`reference/setup.md`](reference/setup.md).

2. **Register the MCP server, then confirm its tools are actually bound** (Streamable HTTP at `http://127.0.0.1:8123/unity-explorer-mcp`, no auth, server name `explorer`). Registration and binding are two different things — you need both.

   **Claude Code** (terminal CLI, VS Code extension, or the Creator Hub's embedded chat):

   ```bash
   claude mcp add --transport http --scope user explorer http://127.0.0.1:8123/unity-explorer-mcp
   ```

   Run it under your shell tool's own timeout (about 15 s). Stock macOS has no `timeout` command: use `perl -e 'alarm 15; exec @ARGV' claude mcp add …`, and write shell waits as counted `for i in $(seq 1 45); do …; sleep 2; done` loops.

   "already exists in local config" means a previous session registered it: nothing to do. In non-terminal harnesses (the VS Code extension among them) the command can hang with no output: read a hang as *probably already registered* and move on to the bind gate without retrying.

   **Codex, Cursor, Gemini CLI, VS Code with Copilot, or any other client**: the full connection details and the config for each are under "Registering in other clients" in [`reference/setup.md`](reference/setup.md). Check the client's config first; an `explorer` entry from an earlier session means there is nothing to add.

   **MANDATORY — bind gate: if the `explorer` tools are not in this session once the readiness probe answers, STOP and ask. Do NOT start the iteration loop over curl.** MCP clients connect when the session starts, so a session that started before the Explorer, or before `explorer` was registered, has no tools, and nothing you can run binds them: only the user can. Open with the situation that applies (*"the Explorer is up, but this session started before it"* or *"the `explorer` server was only just registered"*, *"so the native MCP tools aren't bound"*), then offer three paths, best first:

   - **Reconnect the `explorer` server**: fastest, keeps this conversation. Give the user the exact step for their client, from "Rebinding the tools" in [`reference/setup.md`](reference/setup.md).
   - **Restart session / new tab (Explorer stays up)**: the tools bind at the new session's start. Say it is only a new chat or conversation tab, *not* restarting the app or the Explorer.
   - **The curl fallback**: one shell command per player action, permission prompts on each new call shape, more tokens, and screenshots that arrive as base64 you must decode to a file (`scripts/screenshot.sh` does it). Slower, but every check is still possible.

   If the user's client cannot do Streamable HTTP, the first two paths do not work: say so and ask whether to use the curl fallback.

   Use your client's multiple-choice question tool if it has one (`AskUserQuestion` in Claude Code). Move past this step only when one of these holds:

   - **The tools were already present** (the Explorer was running before this session started). A subagent can only ever be here.
   - **The user rebound them.** Verify by calling a native `explorer` tool (`get_scene_state`).
   - **The user explicitly chose the curl fallback in writing, this session, after being told its costs.** Only then read [`reference/curl-fallback.md`](reference/curl-fallback.md). A working curl probe is not a choice, and neither is silence: the step 1 probe is the only curl call you make before this gate.

   Mention once that starting the Explorer *before* the assistant session, or leaving it running between sessions, skips this gate.

3. **Wait for the world to load**: poll `get_scene_state` until `loadingScreenOn` is false and the scene reports `isReady: true`, with a deadline of about 90 s. Parse the result as JSON: its spacing (`"isReady": true`) defeats a literal grep. While polling keeps failing, the client is most likely on the auth screen (`--skip-auth-screen true` only skips it when a valid identity is cached, and extra `--multi-instance` instances always ask): tell the user to log in, wait for them, then continue.

## The iteration loop

Repeat until **every requirement has proof**: a screenshot or state read demonstrating it, captured from a retail camera mode (`first_person`/`third_person`, not the free camera), with `get_scene_state` healthy and no unexplained errors in the logs. Close-range geometry (clipping, gaps, z-fighting within a few metres of a wall) is the exception: the third-person camera is pulled in there, so inspect it with `set_camera_pose` and keep the retail shot for what a player sees ([`reference/camera-and-movement.md`](reference/camera-and-movement.md) → *Close-range checks*).

1. **Edit** the scene TypeScript in `src/`, reading the owning topic skill before writing an API you can't recall exactly (**stale memory**, below).
   - **Editing `scene.base` or `scene.parcels` means restarting the dev server and relaunching the Explorer** (Scene health).
   - **One write per change**: batch a multi-part change into ONE write, write new modules before wiring them in, and confirm `get_scene_state` still shows a scene before saving again. Two saves seconds apart can load a **torn bundle**, a scene drop only an Explorer relaunch recovers ([`reference/recovery.md`](reference/recovery.md)). Stop the dev server first for a multi-file patch run or a generator script.
   - Hot reload lands within a few seconds; `reload_scene` is the deterministic reset. Both restart the scene from `main()`, resetting toggles, inventory, timers and NPC plans, so re-apply the gameplay state under test before each screenshot, or expose a debug preset.
   - A change that seems absent in-world: Scene health → *failed build*, before you debug the scene.
2. **Confirm the scene is healthy**: `get_scene_state` — a `state` of `JavaScriptError` or `EcsError` means your code crashed the scene runtime.
3. **Read the runtime output**: `get_scene_logs` with `sinceSeq` set to the last sequence number you saw. Scene `console.log` output and exceptions land here, and errors survive in the buffer after they scroll by. The Explorer's own errors arrive only with `includeClient: true`, tagged `[client:<category>]`: never read one of those as a scene fault. When the Explorer shows a scene error, or the MCP is not answering, read the client's `Player.log` before forming a theory: "The Explorer's own log" in [`reference/recovery.md`](reference/recovery.md).
4. **Look and verify**: position the view (`move_to`, `walk`, `look_at`) — `look_at` sets your facing, and `walk` and `screenshot` follow the camera. Then `screenshot` and inspect the image against what the scene code should produce; `get_visible_entities` lists what the camera frames (largest first, with screen rects — frustum only, occlusion not evaluated) without spending an image, and `get_reticle` says what the reticle reaches right now, which is what a player finds by aiming. A short-lived effect (a flash, a burst) is a `capture_sequence`, frames at a true interval written to disk. Framing, free-camera sweeps and precise lines: [`reference/camera-and-movement.md`](reference/camera-and-movement.md).
5. **Exercise behavior**: walk into trigger areas, click, hover, press inputs, sweep a held pointer across the world, chat, emote, and drive the scene's own 2D UI with the `ui_*` tools — then re-screenshot to verify reactions, and read `get_audio_state` for anything that should make a sound (the only channel that can judge a sound cue; no screenshot can). Every one of these has a silent failure mode: read [`reference/interaction.md`](reference/interaction.md) before the first click, hover, key press, or UI call. `list_scene_entities` + `get_entity_details` show the scene's ECS state when visuals aren't enough.
6. **Measure budget & performance** when the question is limits, frame rate, or what to optimize: `get_scene_content_stats`, `get_scene_content_breakdown`, and `get_performance_stats` close a measurement loop — correlate content with measured FPS at a real viewpoint before prescribing anything. Method and interpretation are in [`reference/performance-debugging.md`](reference/performance-debugging.md).

**The Explorer you drive may be the user's own playtest window**: always under the Creator Hub's `launch_preview`, and in any `npm run start` preview they are playing in. `move_to`, `reload_scene`, camera-mode changes and **every file save** (hot reload restarts their run) land on their playtest. Before saving or driving the client, read `get_player_state` (position, velocity) and recent `get_scene_logs` for an active session; while one runs, wait for a break or ask first. For a look-check prefer `set_camera_pose` (the avatar stays put) over `move_to`, and afterwards restore the camera mode you **found** (`first_person` / `drone_view`), not blindly `third_person`.

**Stale memory — your SDK7 API recall is out of date.** The SDK ships components newer than your training data (native `TriggerArea` + `triggerAreaEventsSystem` among them), so failing to recall an API is no evidence it's missing. When you can't recall one exactly, or catch yourself hand-rolling a workaround (polling the player `Transform` for a trigger volume, mutating `engine.PlayerEntity` to move the player), read the topic skill that owns it first; `sdk-scenes` indexes them. Use the official docs only where no skill covers it, and say so when you do.

**Cross-examine** every conclusion: confirm each visual claim with a state read (ECS values via `get_entity_details`, logs, `get_player_state` position), and each state claim with pixels. One channel lies routinely: colliders exist that pixels don't show, entities render invisible while their state looks healthy, animations silently don't play.

- **In-world text is a state read, not a picture:** `get_entity_details` on a `TextShape` entity returns the exact `PBTextShape` string; a downscaled capture is unreadable past a few metres.
- A timed hide or show is proven only by a capture taken after the delay that covers every child that renders, never by one entity's `hidden` label (a `TextShape` child can stay lit under a hidden parent: **advanced-rendering** → *propagateToChildren*).
- When the owner reports a regression after your edits, diff your own changes first, constants you changed for another reason included, before debugging the engine.

**MANDATORY — camera cleanup before finishing.** Whenever you stop working (end of task, handing back to the user, or pausing for their input), restore the scene's intended retail mode as your last camera action: `set_camera_mode third_person` by default, `first_person` when the scene deliberately forces it (a `CameraModeArea` or camera lock covers the play space), never `free`. Confirm via `get_player_state` → `camera.mode` if anything in between could have failed. If you changed nametags with `set_nametags`, set them back to the first call's `previousVisible`: the client keeps the setting, and an Editor session carries it into the next Play run.

## Screenshot frequency & cost

Every `screenshot` tool result lands in your context as an image (~1.2k tokens at 1280×720, scaling with pixel count). Occasional captures through the tool are fine, **one `screenshot` per tool batch**: of two issued together the second fails. **Frequent captures go through the bundled script instead**, which saves frames to disk and prints only the caption; **bursts are `capture_sequence`** (also on disk), which the script's `-n` routes to. Call it by absolute path: `<skill-dir>` is the base directory reported when this skill loaded, and `-h` prints the flags.

```bash
<skill-dir>/scripts/screenshot.sh -o /tmp/shot.jpg     # single frame to a file
<skill-dir>/scripts/screenshot.sh -n 10 -i 0.5         # burst via capture_sequence, for time-based behavior (tweens, animations)
```

Frames default to `$TMPDIR/mcp-shots`. Keep `-d`/`-o` targets out of the scene folder too (or `.dclignore` them): anything left in the project is uploaded on deploy and counts against the per-parcel MB limits. Capture many, view few: for a before/after comparison, read just those two. What a capture waits for, and how `capture_sequence` is gated and paced: "Captures" in [`reference/visuals.md`](reference/visuals.md).

## Scene health

- `scene.json` changes (spawn points, display fields) are not hot-reloaded: restart the `npm run start` process, then `reload_scene`. **A change to `scene.base`, `scene.parcels` or `worldConfiguration` needs more:** the dev server builds the realm's `localSceneParcels` once at start, so restart it, then relaunch the Explorer at the new `scene.base`, never at a position from an earlier launch. Restarting `npm run start` without `--position` does both.
- **A change absent in-world is often a failed build.** The dev server prints one error line with no "Bundle saved" and keeps running, at startup too (only `--no-watch` exits), so read its output first, the first lines included.
  - A bad component value in the composite (an array where `GltfContainer.src` expects a string) fails the build, yet the watcher still sends the reload, so the Explorer reloads the previous `bin/index.js` and `main.crdt`. A `.ts` edit that fails to build sends **no** reload at all.
  - A composite that fails to read, parse or instance (bad JSON, an unknown component): on `@dcl/sdk` 7.36.0+ a failed main composite keeps the previous `main.crdt`, with the warning `main.crdt was not updated because the scene's main composite could not be built…`, so composite edits stop showing until the file is fixed; other composites are left out with a warning (**composites** → *Post-Write Validation*).
  - Output not visible: stop the dev server, run `npm run build` once to see the error, and restart it. While it runs, the dev server is the one writer of `bin/index.js`: no hand-run build, no second `npm run start` in the same folder.
  - A build that passed is not proof the running bundle contains your edit: `grep bin/index.js` for a string literal from it before debugging the scene.
- `reload_scene` waits for the scene to be ready — read its `settled` and `ticksWaited`, and a `warning` names a scene that never got there.
- One parcel is 16×16 m; parcel `(x, y)` spans world positions `(16x..16x+16, 16y..16y+16)`. `--position x,y` spawns at parcel `x,y`; without it the launch uses `scene.base`. Every runtime tool position (`move_to`, `teleport`, `look_at`, click aims) is in these world metres, so add `scene.base` × 16 to a scene-local position or the player lands off-parcel (**creator-hub-mcp** → `reference/preview.md`).
- `teleport` does not move the player in local-scene-development mode, whatever it answers (chat shows "Teleport is not allowed in local scene development mode"). Use `move_to` there; after a `teleport` elsewhere, re-check `get_scene_state` before interacting.
- The desktop client converts the scene's models and `.ttf` fonts to asset bundles before the scene loads, with no flag, so they render as players will see them. **Models loading unoptimized, or a custom font on its fallback**, means the converter did not serve this scene: [`reference/recovery.md`](reference/recovery.md) → *Models unoptimized or fonts on their fallback*.
- **A tool, not the scene, is the suspect** (a result contradicts the scene's own state, or an input tool misbehaves): run the regression rig before concluding the scene is broken — [`reference/recovery.md`](reference/recovery.md) → *Regression rig*.
- **`explorer` tools absent in-session** is the **bind gate**: back to Setup step 2.

## When no tool reads what you need

When no MCP tool reads back the thing you must prove (an avatar hidden, a modifier area applied, a collider's size), **build the check into the scene**: an assertion in scene code that reports PASS/FAIL on an in-world QA panel, written before you start clicking. The reusable shape: [`reference/in-scene-checks.md`](reference/in-scene-checks.md).

When no tool can *do* what the loop needs either (a client shortcut key that is not an SDK input action; `press_input` covers those that are), stop and hand it to the user: name the concrete action you're blocked on and why the existing tools can't cover it. Extending the MCP server or the Explorer is the user's call.
