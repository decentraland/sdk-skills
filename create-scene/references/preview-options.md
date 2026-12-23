# Preview options

Read when choosing how to run a preview: CLI flags for `npx @dcl/sdk-commands start`, their Creator Hub **Play Options** equivalents, and the Creator Hub's Bevy editor renderer (its viewport Run / Pause / Stop).

## Preview CLI flags (`npx @dcl/sdk-commands start`)

| Flag                         | Type        | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ---------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--web` (alias `--bevy-web`) | boolean     | Open the preview in the Bevy Web browser client at `decentraland.org/bevy-web/` instead of the Desktop Explorer; a second-client compatibility check, not the default test. Chromium 142+ requires Local Network Access permission for the page to reach the localhost preview server -- when the browser asks to access apps on your device, click "Allow".                                                                                                                                                                 |
| `--mcp`                      | boolean     | Enable the MCP server in the Explorer (forwarded as a deep-link parameter)                                                                                                                                                                                                                                                                                                                                                                                        |
| `--mcp-port`                 | number      | Port for the MCP server in the Explorer                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `--multi-instance`           | boolean     | Allow running multiple Explorer instances simultaneously                                                                                                                                                                                                                                                                                                                                                                                                          |
| `--no-client`                | boolean     | Suppress auto-launch (desktop deeplink, browser, mobile QR); the file watcher still notifies a desktop Explorer if it connects on its own                                                                                                                                                                                                                                                                                                                         |
| `--no-server`                | boolean     | `@dcl/sdk@auth-server` builds only: do not spawn the Multiplayer Server; use when another preview of this project already runs one (**authoritative-server** → _Running locally_)                                                                                                                                                                                                                                                                                 |
| `--asset-bundles`            | boolean     | Accepted, no effect: the Desktop Explorer always converts the scene's models and `.ttf` fonts to optimized asset bundles locally (first run may take minutes on large scenes; results are cached). Forwarded into the deep link as `local-ab=true`, which the Explorer ignores. To preview raw GLTFs instead, pass `--lsd-raw-gltf` through (`-- --lsd-raw-gltf`; Creator Hub: **Load Raw GLTFs**, below). See **optimize-scene** ("Local Asset Bundle Preview"). |
| `-- <args>`                  | passthrough | Arguments after a standalone `--` are forwarded verbatim into the Explorer deep link as query params (`--key=value`, `--key value`, bare `--key` = true)                                                                                                                                                                                                                                                                                                          |

`--web3` and `--no-debug` (alias `-d`) are no-ops; leave them out.

## Creator Hub Play Options

Equivalent to the CLI flags above. The editor header's split button is labelled **Play** (play icon + "Play"); its dropdown arrow opens the **Play Options** popover. It lists two client rows, picked with a radio:

- **Desktop Client** (default) -- the Unity Desktop Explorer. Hovering this row opens a side flyout with the desktop-only toggles below.
- **Web (Bevy)** -- the Bevy web client; equivalent to `--web`. No toggles of its own.

Desktop Client flyout toggles:

- **Enable Landscape Terrains**: shows the surrounding landscape. Disabled (and forced off) when the scene's own `landscapeTerrain: false` hides it.
- **Multi-Instance Preview**: equivalent to `--multi-instance`. Lets a second Explorer window run alongside the first (testing recipe: **multiplayer-sync** → _Multiplayer Testing_). Only shown when the project is on **`@dcl/sdk` 7.20.4 or later**.
- **Enable MCP Server**: launches with the MCP automation server -- equivalent to `--mcp`. Only shown when the project is on **`@dcl/sdk` 7.25.0 or later**. See the **unity-explorer-mcp** skill.

Below a divider, **Show QR Code for Mobile** is a button (not a checkbox) that opens the mobile preview QR.

**App Preferences → EDITOR → Play Options** holds the persistent preview settings: **Open Debug Console** (on by default), **Enable Landscape Terrains**, and **Load Raw GLTFs** (off by default). The Desktop Explorer previews with locally converted asset bundles; **Load Raw GLTFs** opts out, passing `-- --lsd-raw-gltf` (deep-link param `lsd-raw-gltf`) so models load as raw GLTFs. The Explorer reads it only at startup, so changing it restarts a running preview on the next Play. It needs a scene `@dcl/sdk-commands` with `--` passthrough (7.26.0+; older ones drop the flag silently), and the Web (Bevy) client, mobile and the Creator Hub MCP's `launch_preview` ignore it. **Skip Auth Screen** has no checkbox; it stays on unless `--multi-instance` forces a per-window login.

## Bevy editor renderer

Bevy is the editor's default renderer. **Settings > Editor**, first section **Scene renderer**: the toggle **Use the Bevy renderer** (off = Babylon); open scenes reload when it changes. A scene whose `@dcl/sdk-commands` is older than **7.24.0** opens in Babylon whatever the setting, with a notice whose **Update dependencies** button installs the updates and switches to Bevy. The Bevy editor supports gizmos, multi-select, free-fly camera, spawn point visualization, drag-drop assets, animation clip dropdown, lock/hide entities, screenshots, and hot-reload. It also loads **custom items** and shows **hover hints** (the entity's `PointerEvents` `hoverText`, e.g. "Press E") in the viewport.

Bevy editor behaviour that differs from normal Bevy use: every scene opens **muted** (viewport speaker toggle, tooltip *Turn scene sound on*; scene audio, video and footsteps silent until unmuted, not remembered across opens); in the **Free camera** no avatar is shown and WASD or the arrow keys / Space / E / Q fly the camera, the mouse wheel or trackpad zooms, and the camera cannot go below Y = 0.1 (the avatar appears on **Run** or with **Follow player**); holding **Shift** during a gizmo drag toggles snapping, as in Babylon; dragging in the viewport, except on a gizmo handle, draws a selection box (**Shift** adds, **Ctrl/Cmd** removes, **Esc** cancels). **Autosave is always on**: no Save button, no Ctrl/Cmd+S, and the Creator Hub title bar shows the save status after the scene name (Babylon keeps its Save button and autosave toggle).

**Viewport toolbar run controls** (centre of the bar; the editor header's **Play** is the separate Explorer preview):

| State | Buttons | Viewport |
|---|---|---|
| **Stopped** (on open) | **Run**, **Reload** (resets the scene without running it) | Editing on |
| **Running** | **Pause**, **Stop** | Green outline. **Run** from stopped switches the camera to **Follow player** and hands the keyboard to the engine, so WASD walks the player at once. Viewport editing is off: clicks and keys reach the scene, gizmo tools are disabled |
| **Paused** | **Resume**, **Stop** | Blue outline, editing back on |

**Stop** resets the scene to its initial state, puts the player back at the spawn point and returns a following camera to **Free camera**. A code change while running hot-reloads the scene and leaves the player where they stood. A runtime error stops the scene with *The scene has a runtime error and can't run*; React `Warning:` logs do not. **Shift+C** switches Follow player / Free camera in every state, running included; the same choice is in the toolbar's ⋮ menu (*More options* → Camera).

**What the viewport shows depends on the run state.** The editor changes only its own copy in the engine, never the scene's CRDT or composite:

| State | Lighting and sky | Scene UI | Entities attached to camera or player | Editor `Placeholder`s |
|---|---|---|---|---|
| **Stopped** (on open, after Stop) | Editor noon: the root `LightSource`, `GlobalLight`, `Sun`, `Skybox`, `EnvironmentFog` and `SkyboxTime` the scene sets are removed, so sky, sun and fog reset to the defaults and the clock is pinned at noon | Hidden | Hidden with the **Free camera** (parented through Transform to `engine.CameraEntity` / `engine.PlayerEntity`, or `AvatarAttach` with no `avatarId`); shown with **Follow player** | Shown (trigger areas, invisible walls, sound emitters) |
| **Running** | The scene's own lighting, sky, sun, fog and time | Shown | Shown, as in-world | Hidden: the authored model, or nothing |
| **Paused** | Kept from Running (sky, sun and fog included), sky clock held | Kept | Kept | Hidden |

So judge night scenes, `LightSource` flashlights, scene UI and invisible items only after **Run**, or in the Explorer preview. Entities that scene code creates and parents to the camera at runtime can still follow the Free camera after a Pause.

The editor realm, a `sdk-commands start` of the scene that feeds the viewport, also runs the scene's Multiplayer Server when the scene uses the `@dcl/sdk@auth-server` SDK (no other SDK spawns one), and restarts it after a crash; the header's **Play** preview shares that server: **authoritative-server** → *Running locally*.

Bevy editor limitations to know before recommending it:

- **The Metrics tab is disabled** ("Scene metrics are only available with the Babylon renderer"). Run the scene preview to view the metrics.
- **`editor_screenshot` (Creator Hub MCP) errors under Bevy.**
- **Opening the UI Editor's 2D mode freezes the scene** (see **build-ui**).
