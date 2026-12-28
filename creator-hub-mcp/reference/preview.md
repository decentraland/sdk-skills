# Preview lifecycle: details and recipes

Read this when `launch_preview` fails or hangs, `preview_status` disagrees with what you see, you need to close a stale Explorer, or you pass positions to `explorer_*` tools. The rules are in `SKILL.md` → Preview lifecycle.

## Why a second `launch_preview` fails

Each launch passes a fresh MCP port, and the single-instance desktop Explorer hands the new deep link to the window already open, which keeps its old port. After ~45 s of retries the Hub returns:

> The preview launched but its MCP server never answered. The Explorer may still be starting, or this build has no MCP support. (TypeError: fetch failed)

That failure **also kills the dev server it just started**, leaving the Explorer on a dead realm.

## Windows: the first `launch_preview` never connects

Same error, on a first launch with no other Explorer open: the Explorer is listening on the default MCP port 8123, not on the Hub's port. The Hub's `--mcp-port <n>` becomes the last parameter of the deep link (unless **Load Raw GLTFs** is on, which adds one after it), Windows appends `/` to it, and `<n>/` fails integer parsing (**unity-explorer-mcp** → `reference/setup.md` → *Launch flags and errors*).

- **Tell it apart from the second-launch case:** no Explorer was running before the call (`Get-Process Decentraland`), and the one it opened answers at `http://127.0.0.1:8123/unity-explorer-mcp` (probe: **unity-explorer-mcp** → Setup step 1). If 8123 was taken, the Explorer tries the next ports, 10 in all, so probe 8123 to 8132 before ruling this out. A window left from an earlier launch answers on its old port instead.
- **Route around it:** run the dev server by hand with another parameter last in the deep link, as that `setup.md` entry shows (with its caveats), and drive the Explorer through its own MCP (**unity-explorer-mcp**). The Explorer is on a dead realm by now; closing or relaunching it goes through that skill's launch/kill gate: ask the user first.

## `launch_preview` blocks; `package.json` lifecycle scripts do not run

- `launch_preview` returns only once the scene is ready: up to 45 s for the Explorer's MCP to connect plus a 90 s ready timeout. `preview_status` can also block up to **90 s** on an Explorer that is up but not ready, so a long hang there is not a crash. A client needs a per-call timeout well above the MCP SDK's 60 s default.
- Creator Hub **Play** and `launch_preview` invoke sdk-commands directly, so `package.json` `prestart` / `prebuild` scripts do not run (they run only under `npm run start` / `npm run build`). Commit a generated file the scene needs, or run the generator before Play.

## Runtime tool positions are world metres

Every position passed to an `explorer_*` tool (`explorer_move_to`, `explorer_teleport`, `explorer_look_at`, click aims) is in world metres: scene-local x/z plus `scene.base` × 16 (parcel mapping: **unity-explorer-mcp** → Scene health). A scene-local position sends the player off-parcel, and every runtime tool then answers "No scene world found at the current parcel".

## `Tool call interrupted: the session ended…`

On `launch_preview` / `preview_status` this is the creator stopping the turn: the chat's stop control kills the CLI while the tool blocks, and the preview usually keeps running. Check the OS for the Explorer and read the log before concluding anything, and keep "`launch_preview` ends the session" out of the project's notes.

## Every `explorer_*` call fails with `fetch failed`

Check `pgrep -fl '[M]acOS/Explorer'` (Windows: `Get-Process Decentraland`):

- **No Explorer**, while `preview_status` says `running: true`: the app is gone, not the scene broken. `stop_preview`, then one `launch_preview`.
- **Explorer alive:** the window is not bound to this preview's MCP port (an earlier launch's window, one opened without MCP, or the client restarted). It is not the sign-in screen: a bound window answers `explorer_call get_scene_state` while signing in (`loadingStage: AuthenticationScreenShowing`), and `preview_status`'s "may be on the login screen" is printed whenever readiness times out. Compare the Explorer's start time (`ps -o lstart= -p <pid>`) with your launch, then tell the creator and ask before closing anything.

## Checking and closing the Explorer

Ask first when the user owns that window. The commands for macOS and Windows (watchdog first, then the Explorer, then wait for the exit) are in **unity-explorer-mcp** → `reference/recovery.md` → *Counting and killing Explorer processes*; keep the brackets in their patterns. Confirm it exited, then `launch_preview` **once**.
