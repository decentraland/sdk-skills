# Local Testing and Error Signatures

## The local server

- `npm start` and Creator Hub **Play** both spawn the server next to the preview (`Starting Multiplayer Server (bevy) with realm: http://localhost:<port>`; preview port 8000, or the next free one). Under the Hub's Bevy renderer **Play** shares the editor realm's server instead (below).
- **Only one server may own a scene.** A second one exits with code 1 (`already served by another local server`). The server binds no local port, so a leftover preview does not block a restart, but a leftover *server* does: kill the old preview's process tree first, or run the new one with `--no-server`. A `server-storage.json.lock` left by a crashed preview is reported by pid and must be deleted by hand.
- **The CLI never restarts the server.** After `Multiplayer Server exited with code N. The preview keeps running without it`, clients stay unsynced (`isStateSyncronized()` false) until you restart the preview. If every file save kills the server, the build is older than `7.31.1-40536151736`: reinstall from the tag.
- **A preview can open without its server.** Search the CLI output or the Creator Hub log for `Failed to start Multiplayer Server`, `Multiplayer Server is not running` or `Multiplayer Server exited`.
- A preview that dies in a loop on `TypeError: message.recipients is not iterable` is a comms-relay dependency, not scene code: **multiplayer-sync** → *Troubleshooting*.
- Local storage file, and how installs delete it: `{baseDir}/references/storage.md` → *Local file*.

## Creator Hub

- **Log**: the local server's output, the scene's server-side `console.log` included, is in the Hub's main log, on lines containing `[UtilityProcess]` and `[Server]`; read from the last `Starting Multiplayer Server` line. Paths: **creator-hub-mcp** → `reference/recovery.md`.
- **Bevy renderer** (the default; Settings > Editor > *Scene renderer*): the editor realm (a `sdk-commands start --no-client --data-layer` of the scene) runs the scene's server, only when the scene uses the `@dcl/sdk@auth-server` SDK. **Play** then starts its preview with `--no-server` (when the scene's sdk-commands declares that flag), so there is one server per scene and the preview console shows its `[Server]` lines. A **Play** pressed before the editor realm is up still spawns a second server, which exits with code 1.
- **The editor restarts that server after a crash**: after 1 s, 3 s, then 9 s, at most 3 restarts in 60 s, with a toast and a **Retry** button once it gives up. Exit code 78 (the server cannot run on this machine) is never restarted.
- **If the editor realm stops while a Play preview runs** (renderer switched, realm crash), that preview has no server until it restarts; its console says so, and the next **Play** relaunches it with its own server.

## Error signatures

Seen in local and deployed server logs. The first two mean client-only code runs on the server; they don't crash it, but the noise buries real logs. Gate that code behind `!isServer()`.

| Log line | Cause and fix |
|---|---|
| `RemoteError: not implemented` on `EngineApi.subscribe('comms')` | a `MessageBus` listener (`.on()`) was registered on the server |
| `400 Invalid metadata content` from `comms-gatekeeper.decentraland.org` | server code called a client-context platform API via `signedFetch` |
| `Error in https://storage.decentraland.org/values/<KEY> endpoint` (or `.../players/<address>/values/<KEY>`) with a 404 `response` | a `Storage.get` of a key that does not exist, logged by builds older than `7.30.2-38470202470`; the call still resolves `null`. Reinstall from the tag, or create a polled key with its "off" value |
| `syncEntity failed because the id provided is already in use` | an explicit sync id collided: usually a per-player id hashed from the address (`{baseDir}/references/server-patterns.md` → *Per-Player Synced Entities*), or a remove-and-recreate with the same id. Create fixed-id entities once and reuse them (**multiplayer-sync** → `references/networking-patterns.md`) |
| `[mutable] Component <name> for <id> not found`, every frame | a cached entity handle went stale on a long-running server: same section |
| `Engine is already sealed` | a component defined in a module loaded by a dynamic `import()`: **SKILL.md** → *Server/Client Branching* |
