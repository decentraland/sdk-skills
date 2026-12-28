# Smooth screen recording on macOS (`capture_play.py take … --screen`)

Read before the first `--screen` take. Frame bursts need only step 3, from **Server** to **Launch**; stills do not need this file. On Windows or Linux the launch flags are the same, with that system's Decentraland executable; the rest is macOS only. The takes themselves, hiding the UI and the avatar check are in `{baseDir}/references/video-capture.md`; Retina scaling, raw files and game audio are in the header of `capture_play.py`.

## 1. Check the Screen & System Audio Recording permission before mentioning it

- `screencapture -x -D 1 -v -V 1 /tmp/check.mov` writes a file only when it is granted (`probe --screen` runs the same 1 s check). `swift -e 'import CoreGraphics; print(CGPreflightScreenCaptureAccess())'` answers without a prompt.
- Every `swift -e` call here needs the Xcode Command Line Tools: run `xcode-select -p` first, and when it prints no path skip the `swift` calls (without the tools `swift` opens an install dialog). The 1 s check is enough, and the probe frame shows where the window sits.

**Granted**: go to step 2. **Not granted**:

1. Find the responsible app; the grant belongs to it, not to the shell. `python3 -c 'import ctypes,os; print(ctypes.CDLL(None).responsibility_get_pid_responsible_for_pid(os.getppid()))'`, then `ps -o comm= -p <pid>` (`capture_play.py` prints its name and path in its error). Usually Terminal, iTerm, VS Code, Cursor, the Claude desktop app, or Decentraland Creator Hub when the assistant runs inside it.
2. `swift -e 'import CoreGraphics; print(CGRequestScreenCaptureAccess())'` from the shell has macOS prompt for that app.
3. Walk the creator through it; only they can click the toggle: the prompt, or `open "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"` and that app's toggle (the + button adds it when it is not listed). Then run the check again.
4. If it still fails, macOS needs that app quit and reopened. When it runs this session (Creator Hub, an IDE, the desktop app), reopening ends the session, so **say so first**; they resume by reopening it and asking to continue the recording (the kit, `takes.py` and the takes on disk carry the state). Restarting Creator Hub also ends its preview (dev server and Explorer): relaunch both.

The permission stays on for that app until they turn it off in the same pane.

## 2. Privacy

**The whole display is recorded**, HUD and anything else on it included. Ask the creator to turn on Do Not Disturb and move chats, mail and private windows off that display.

## 3. Launch, size and place the Explorer yourself

Use a 1920×1080 display.

- **Server**: reuse Creator Hub's preview server when it runs. Its port changes on every Hub restart, so read it from `lsof -iTCP -sTCP:LISTEN -P` or `ps` and put it in `--realm`; a second dev server exits when the scene has a multiplayer server, which holds a scene lock. Otherwise start one with no client (`npm run start -- --no-client`, port 8000).
- **Close the preview's Explorer first.** This is **unity-explorer-mcp**'s launch/kill gate: ask the creator before closing it, have them quit it (Cmd+Q) when your harness cannot, and wait until the process is gone.
- **Launch**:
  ```bash
  open -n "$HOME/Library/Application Support/DecentralandLauncherLight/latest/Decentraland.app" --args --realm http://127.0.0.1:<port> --local-scene true --position <scene.base> --dclenv org --hub true --skip-auth-screen true --skip-version-check true --mcp true --disable-hud --windowed-mode --resolution 1920x1080
  ```
- **MCP port**: 8123. For another port change both ends: the client's `--mcp-port <port>` and `MCP_PORT=<port>` for `capture_play.py`. Creator Hub's own preview may use another MCP port: read it from `lsof` as above.
- **Place the window** through Unity's prefs. Under a 1080p display's menu bar and title bar it renders 1920×1018.
  1. Note the current values (`defaults read com.Decentraland.Explorer`).
  2. Set `defaults write com.Decentraland.Explorer "Screenmanager Window Position X" -int <n>` and `UnitySelectMonitor -int <index>`.
  3. Read the window's real bounds (no permission needed) and adjust X until it sits on the target display (X is not the global x coordinate): `swift -e 'import CoreGraphics; for w in CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as! [[String: Any]] where (w["kCGWindowOwnerName"] as? String ?? "").hasPrefix("Decentraland") { print(w["kCGWindowBounds"]!) }'`
  - `"Screenmanager Fullscreen mode"` does not stick: the Explorer re-applies its own display settings at launch and rewrites those keys.
- **Check the frame**: collapse LOCAL TOOLS (`video-capture.md` > Hide the platform UI), then `probe --screen --display N` and read the frame it saves (`$CAPTURE_OUT/_raw/probe-display<N>.jpg`): no nav bar, no chat box. Check for nametags in the first take, since `take` hides them.
- **Restore the prefs after the session.** The Explorer rewrites them when it quits, so after it has quit write the noted values back, and `defaults delete com.Decentraland.Explorer "<key>"` each key that did not exist before.

## 4. After the first take

Read the fps it prints; the Explorer's rate depends on the scene and GPU. The recorder itself reached ~57 fps on a 1080p display (not yet measured on a live Explorer take).

Record game audio only to mix it back in with the edit's `sounds` (`video-posts.md` > Audio), through `--audio-device`: the edit plays footage muted, and `screencapture -g` would record the microphone, not the game.
