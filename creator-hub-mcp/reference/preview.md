# Preview lifecycle: details and recipes

Read this when `launch_preview` fails or hangs, `preview_status` disagrees with what you see, you need to close a stale Explorer, or you pass positions to `explorer_*` tools. The rules are in `SKILL.md` → Preview lifecycle; the source-level mechanism is in [`internals.md`](internals.md) → Preview lifecycle.

## Why a second `launch_preview` fails

Each launch passes a fresh MCP port, and the single-instance desktop Explorer hands the new deep link to the window already open, which keeps its old port. After ~45 s of retries the Hub returns:

> The preview launched but its MCP server never answered. The Explorer may still be starting, or this build has no MCP support. (TypeError: fetch failed)

That failure path **also kills the dev server it just started**, leaving the Explorer orphaned on a dead realm. `preview_status` can block up to **90 s** polling an Explorer that is up but not ready, so a long hang there is not a crash.

## Windows: the first `launch_preview` never connects

Same error as above, on a first launch with no other Explorer open. The Explorer is up but listening on the default MCP port 8123, not on the Hub's port. The Hub's `--mcp-port <n>` becomes the last parameter of the `decentraland://` deep link (unless **Load Raw GLTFs** is on, which forwards `--lsd-raw-gltf` after it), Windows appends `/` to it, and `<n>/` fails integer parsing: the mechanism is in **unity-explorer-mcp** → `reference/setup.md` → *Launch flags and errors* (creator-hub `main/src/modules/cli.ts`, sdk-commands `start/explorer-alpha.ts`, unity-explorer `ApplicationParametersParser.cs`, `McpServerPlugin.cs`, read 2026-12-15; in-world 2026-12).

- **Tell it apart from the second-launch case:** no Explorer was running before you called `launch_preview` (`Get-Process Decentraland` before the call), and the one it opened answers at `http://127.0.0.1:8123/unity-explorer-mcp` (probe: **unity-explorer-mcp** → Setup step 1). If 8123 was taken, the Explorer tries the next ports, 10 in all, so probe 8123 to 8132 before ruling this out (unity-explorer `McpServerPlugin.cs`, `PORT_ATTEMPTS`). A window left from an earlier launch answers on its old port instead.
- **Route around it:** run the dev server by hand with another parameter last in the deep link, as that `setup.md` entry shows (with its caveats), and drive the Explorer through its own MCP (**unity-explorer-mcp**). The failed launch already killed its dev server, so the Explorer is on a dead realm; closing or relaunching it goes through that skill's launch/kill gate: ask the user first.

## `launch_preview` blocks; `package.json` lifecycle scripts do not run

- `launch_preview` returns only once the scene is ready: up to 45 s for the Explorer's MCP to connect plus a 90 s ready timeout, and `preview_status` can block up to 90 s (above). A hand-rolled MCP client needs a per-call timeout well above the MCP SDK's 60 s default (creator-hub `explorer-gateway.ts`, `CONNECT_TIMEOUT_MS` / `READY_TIMEOUT_MS`; observed 2026-11-06).
- Creator Hub **Play** and `launch_preview` invoke sdk-commands directly, so `package.json` `prestart` / `prebuild` scripts do not run (they run only under `npm run start` / `npm run build`). A generated file the scene needs must be produced by another route, such as committing it or running the generator before Play.

## Runtime tool positions are world metres

Every position passed to an `explorer_*` tool (`explorer_move_to`, `explorer_teleport`, `explorer_look_at`, click aims) is in world metres: scene-local x/z plus `scene.base` × 16 (parcel mapping: **unity-explorer-mcp** → Scene health). A scene-local position sends the player off-parcel, and every runtime tool then answers "No scene world found at the current parcel" (in-world, 2026-11-06).

## `Tool call interrupted: the session ended…`

On `launch_preview` / `preview_status` this is the creator stopping the turn, not a preview failure. Both tools block for a long time; inside the embedded assistant the chat's stop control kills the CLI child meanwhile, and the tool call reports itself interrupted. Four such interruptions in one session (2026-10-08) each coincided with the creator's next message, and the preview was running the whole time. `pgrep` the Explorer and read the log before concluding anything, and keep "`launch_preview` ends the session" out of the project's notes.

## The Explorer closed while `preview_status` says `running: true`

The sdk-commands child is still alive, so the handle still says yes, while every `explorer_*` call fails with `fetch failed` (observed 2026-10-12). A string of `fetch failed` results means "the app is gone", not "the scene is broken". Confirm with `pgrep -fl '[M]acOS/Explorer'`, then `stop_preview` followed by one `launch_preview`.

If `pgrep` shows the Explorer **alive** while `explorer_*` calls fail with `fetch failed`, the window is not bound to this preview's MCP port (an earlier launch's window, one opened without MCP, or the client restarted). It is not the sign-in screen: a bound window answers `explorer_call get_scene_state` while signing in (`loadingStage: AuthenticationScreenShowing`), and `preview_status`'s "may be on the login screen" is printed whenever readiness times out. Compare the Explorer's start time (`ps -o lstart= -p <pid>`) with your launch, then tell the creator and ask before closing anything.

## Checking and closing the Explorer

macOS:

```bash
pgrep -fl '[M]acOS/Explorer'    # the Explorer app itself
pgrep -fl '[d]cl_watchdog'      # its watchdog, from /Applications/Decentraland.app
```

Keep the brackets in these patterns. `pgrep -f` / `pkill -f` match against every process's full command line, and many agent shell tools run commands as `bash -c "<command>"`, so a plain pattern also matches the wrapper shell: the check reports a live Explorer that isn't there, and `pkill` kills the shell running it. `[d]cl_watchdog` still matches the real process, but never the command text itself.

Close a stale instance, **confirm it exited**, then `launch_preview` **once**:

```bash
pkill -f '[d]cl_watchdog'; pkill -f '[D]ecentraland.app/Contents/MacOS/Explorer'
for i in $(seq 1 30); do pgrep -f '[M]acOS/Explorer' >/dev/null || break; sleep 1; done   # wait up to 30 s
```

Windows: the Explorer is `Decentraland.exe` and the watchdog `dcl_watchdog.exe`. In PowerShell (matching by process name, so the check never matches the shell running it):

```powershell
Get-Process Decentraland, dcl_watchdog -ErrorAction SilentlyContinue        # is either alive?
Stop-Process -Name dcl_watchdog -Force -ErrorAction SilentlyContinue        # watchdog first: it reacts to a non-zero Explorer exit
Stop-Process -Name Decentraland -Force -ErrorAction SilentlyContinue
Wait-Process -Name Decentraland -Timeout 30 -ErrorAction SilentlyContinue   # confirm it exited
```

Relaunching once after a confirmed exit connected first try on both attempts in testing.
