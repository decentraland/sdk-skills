# Preview options

## Preview CLI flags (`npx @dcl/sdk-commands start`)

| Flag | Effect |
| --- | --- |
| `--web` (alias `--bevy-web`) | Open the preview in the Bevy Web browser client at `decentraland.org/bevy-web/` instead of the Desktop Explorer: a second-client compatibility check, not the default test. Chromium 142+ asks for Local Network Access permission (access to apps on your device) so the page can reach the localhost preview server: click "Allow" |
| `--mcp` | Enable the MCP server in the Explorer |
| `--mcp-port <n>` | Port for that MCP server |
| `--multi-instance` | Allow several Explorer instances at once |
| `--no-client` | Suppress auto-launch (desktop deeplink, browser, mobile QR); the file watcher still notifies a desktop Explorer that connects on its own |
| `--no-server` | `@dcl/sdk@auth-server` builds only: do not spawn the Multiplayer Server; use when another preview of this project already runs one (**authoritative-server** → _Running locally_) |
| `--asset-bundles` | Accepted, no effect (sent as `local-ab=true`, which the Explorer ignores): the Desktop Explorer always converts the scene's models and `.ttf` fonts to asset bundles locally. The first run may take minutes on large scenes; results are cached. For raw GLTFs pass `-- --lsd-raw-gltf`. See **optimize-scene** ("Local Asset Bundle Preview") |
| `-- <args>` | Everything after a standalone `--` is forwarded verbatim into the Explorer deep link as query params (`--key=value`, `--key value`, bare `--key` = true) |

`--web3` and `--no-debug` (alias `-d`) are no-ops; leave them out.

## Creator Hub Play Options

The editor header's **Play** split button runs the preview; its dropdown arrow opens the **Play Options** popover with two client rows:

- **Desktop Client** (default): the Unity Desktop Explorer. Hovering the row opens a flyout with its toggles:
  - **Enable Landscape Terrains**: shows the surrounding landscape. Forced off when the scene's own `landscapeTerrain: false` hides it.
  - **Multi-Instance Preview**: `--multi-instance` (testing recipe: **multiplayer-sync** → _Multiplayer Testing_). Only shown on **`@dcl/sdk` 7.20.4 or later**.
  - **Enable MCP Server**: `--mcp` (**unity-explorer-mcp**). Only shown on **`@dcl/sdk` 7.25.0 or later**.
- **Web (Bevy)**: `--web`. No toggles of its own.

Below them, **Show QR Code for Mobile** opens the mobile preview QR.

**App Preferences → EDITOR → Play Options** holds the persistent settings:

- **Open Debug Console** (on by default) and **Enable Landscape Terrains**.
- **Load Raw GLTFs** (off by default): passes `-- --lsd-raw-gltf`, so models load as raw GLTFs instead of locally converted asset bundles. The Explorer reads it only at startup, so changing it restarts a running preview on the next Play. It needs `@dcl/sdk-commands` 7.26.0+ in the scene (older ones drop the flag silently). The Web (Bevy) client, mobile and the Creator Hub MCP's `launch_preview` ignore it.
- **Skip Auth Screen** has no checkbox; it stays on unless `--multi-instance` forces a per-window login.

## Bevy editor renderer

Bevy is the editor's default renderer. **Settings > Editor** → **Scene renderer** → **Use the Bevy renderer** turns it off (= Babylon); open scenes reload when it changes. A scene whose `@dcl/sdk-commands` is older than **7.24.0** opens in Babylon whatever the setting, with a notice whose **Update dependencies** button installs the updates and switches to Bevy.

It supports gizmos, multi-select, free-fly camera, spawn point visualization, drag-drop assets, animation clip dropdown, lock/hide entities, screenshots, hot-reload, **custom items** and **hover hints** (the entity's `PointerEvents` `hoverText`).

- **Every scene opens muted** (scene audio, video and footsteps) until the viewport speaker toggle *Turn scene sound on* is used; it is not remembered across opens.
- **Free camera**: no avatar is shown (it appears on **Run** or with **Follow player**). WASD or the arrow keys / Space / E / Q fly, the mouse wheel or trackpad zooms, and the camera cannot go below Y = 0.1.
- **Shift** during a gizmo drag toggles snapping, as in Babylon. Dragging elsewhere draws a selection box (**Shift** adds, **Ctrl/Cmd** removes, **Esc** cancels).
- **Autosave is always on**: no Save button, no Ctrl/Cmd+S; the title bar shows the save status after the scene name. Babylon keeps its Save button and autosave toggle.

**Viewport toolbar run controls** (the editor header's **Play** is the separate Explorer preview):

| State | Buttons | Viewport |
|---|---|---|
| **Stopped** (on open) | **Run**, **Reload** (resets the scene without running it) | Editing on |
| **Running** | **Pause**, **Stop** | Green outline. **Run** from stopped switches to **Follow player** and gives the keyboard to the engine, so WASD walks the player. Viewport editing is off: clicks and keys reach the scene, gizmo tools are disabled |
| **Paused** | **Resume**, **Stop** | Blue outline, editing back on |

- **Stop** resets the scene to its initial state, puts the player back at the spawn point and returns a following camera to **Free camera**.
- A code change while running hot-reloads the scene and leaves the player where they stood.
- A runtime error stops the scene with *The scene has a runtime error and can't run*; React `Warning:` logs do not.
- **Shift+C** switches Follow player / Free camera in every state; also in the toolbar's ⋮ menu (*More options* → Camera).

**What the viewport shows depends on the run state.** The editor changes only its own copy in the engine, never the scene's CRDT or composite:

| State | Lighting and sky | Scene UI | Entities attached to camera or player | Editor `Placeholder`s |
|---|---|---|---|---|
| **Stopped** (on open, after Stop) | Editor noon: the root `LightSource`, `GlobalLight`, `Sun`, `Skybox`, `EnvironmentFog` and `SkyboxTime` the scene sets are removed, so sky, sun and fog reset to the defaults and the clock is pinned at noon | Hidden | Hidden with the **Free camera** (parented through Transform to `engine.CameraEntity` / `engine.PlayerEntity`, or `AvatarAttach` with no `avatarId`); shown with **Follow player** | Shown (trigger areas, invisible walls, sound emitters) |
| **Running** | The scene's own lighting, sky, sun, fog and time | Shown | Shown, as in-world | Hidden: the authored model, or nothing |
| **Paused** | Kept from Running, sky clock held | Kept | Kept | Hidden |

**Judge night scenes, `LightSource` flashlights, scene UI and invisible items only after Run**, or in the Explorer preview. Entities that scene code creates and parents to the camera at runtime can still follow the Free camera after a Pause.

The editor realm (a `sdk-commands start` that feeds the viewport) also runs the scene's Multiplayer Server when the scene uses the `@dcl/sdk@auth-server` SDK, and restarts it after a crash; the header's **Play** preview shares that server: **authoritative-server** → *Running locally*.

Bevy editor limitations:

- **The Metrics tab is disabled** ("Scene metrics are only available with the Babylon renderer"): run the scene preview to view the metrics.
- **`editor_screenshot` (Creator Hub MCP) errors under Bevy.**
- **Opening the UI Editor's 2D mode freezes the scene** (see **build-ui**).
