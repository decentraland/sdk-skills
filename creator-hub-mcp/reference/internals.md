# Creator Hub MCP internals

Read this to report a Hub bug with specifics, or to check whether a rule in this skill still holds against newer Creator Hub source.

**Skill path the Hub depends on:** the embedded assistant's prompt names `deploy-scene/references/cleanup-pass.md` for "get this scene ready to publish". Moving or renaming that file here breaks it.

## Mechanisms

- **Data layer:** under Bevy the app logs it as `[UtilityProcess] Running "sdk-commands start --port <n> --no-browser --no-client --data-layer"`: an ephemeral port, and the *scene's* own `node_modules/@dcl/sdk-commands`. The Electron main process only reads the composite.
- **Outside access:** the assistant has one token per app run; outside agents share a second one that exists only while access is on. `.mcp.json` counts as the Hub's own only when its single server is `creator-hub` on `http://127.0.0.1:`.
- **`No scene is open.`** is checked first by every tool, mutations included. `No editor window is open.` means only that the main window is missing.
- **Dependency changes:** a rewrite of `package.json` / `package-lock.json` with the same content restarts nothing, and tools do not answer *data layer stopped* during a planned restart. Publish imports the scene's `@dcl/sdk-commands` in a new Node process each time.
- **Preview:** `stop_preview` kills the `sdk-commands start --explorer-alpha --hub … --mcp --mcp-port <n>` child (logged as `[UtilityProcess] Killing process "…"`). sdk-commands opened the Explorer through a `decentraland://` link, so it is not in that process tree. `preview_status`'s `running` means that child is alive; it does not probe the Explorer.
- **Second launch:** each `launch_preview` takes a fresh ephemeral MCP port (`[Gateway] launching preview … with MCP on :53880`). That the open single-instance window keeps the old port is an inference, not read off the Explorer source.
- **Dev-server watch:** `sdk-commands start` ignores `node_modules`, `dist`, `*.crdt`, `*.d.ts` and its output file.
- **Out-of-bounds check (Babylon):** tests each entity's bounding mesh against the layout.

## Where to look

In the Creator Hub workspace, `apps/creator-hub/` of `decentraland/dcl-one`; `main/`, `renderer/`, `preload/` are under `packages/creator-hub/`.

| Area | File |
| --- | --- |
| Tools, tokens, timeouts, `ask_user` | `main/src/modules/scene-mcp.ts`; `renderer/src/modules/rpc/scene/client.ts` |
| `create_entities` limits and names | `shared/types/scene-entities.ts`; `packages/inspector/src/lib/rpc/scene/create-entities.ts` |
| Scene settings, spawn points | `packages/inspector/src/lib/rpc/scene/server.ts` |
| Discovery files, access requests | `main/src/modules/mcp-discovery.ts`, `project-config-files.ts` |
| Data layer supervision, dependency restarts | `main/src/modules/bevy-realm.ts` |
| Preview | `main/src/modules/explorer-gateway.ts`, `cli.ts` |
| Thumbnails | `preload/src/modules/workspace.ts` |
| Bevy metrics and mute | `packages/inspector/src/lib/renderer/bevy/BevyRenderer.ts`, `packages/inspector/scripts/bevy-engine-host/editor-audio.js` |
| Bundled Node | `main/src/modules/node-runtime.ts` |
