# Blender MCP: setup and troubleshooting

Read this only when the user asks to set up the Blender MCP, or when its tools exist but do not connect. How to choose between the MCP and headless Blender: **add-3d-models** → *RULE: never fall back to headless silently*.

All three parts must be alive for tools to work ([source + docs](https://projects.blender.org/lab/blender_mcp)):

```
MCP client (this agent) ⇐ MCP/stdio ⇒ blender-mcp (Python process) ⇐ TCP localhost:9876 ⇒ MCP add-on inside Blender
```

> **Security note (from the official docs):** the MCP server executes generated Python in Blender with no guards. Keep edits scoped to the scene's model files, and don't touch unrelated .blend data.

## 1. Install and register (first time only)

Confirm each requirement with the user rather than assuming:

- **Blender 5.1 or newer** (`blender --version`): the add-on will not install on older versions. Update via [blender.org/download](https://www.blender.org/download/).
- **The MCP add-on** (id `mcp`, by Blender Lab). From [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/), drag the **"Drag and Drop into Blender"** button into a Blender window **twice**: the first drop adds the Blender Lab extension repository (`lab.blender.org`), the second installs the add-on. Alternatively download the zip and use Preferences → Get Extensions → **Install from Disk** ([manual](https://docs.blender.org/manual/en/latest/editors/preferences/extensions.html#install)).
- **Allow Online Access** enabled (Preferences → System → Network).
- **The MCP server package**, cloned locally (needs `git` and [`uv`](https://docs.astral.sh/uv/), Python ≥ 3.10):

  ```bash
  cd $HOME && git clone https://projects.blender.org/lab/blender_mcp.git
  ```

- **Register with the MCP client.** For Claude Code:

  ```bash
  claude mcp add --scope user blender -- uv --directory $HOME/blender_mcp/mcp run blender-mcp
  ```

  For other clients, the equivalent config-file entry ([setup wiki](https://projects.blender.org/lab/blender_mcp/wiki/Setup); replace `$HOME` with an absolute path if the client doesn't expand variables):

  ```json
  { "mcpServers": { "blender": { "command": "uv", "args": ["--directory", "$HOME/blender_mcp/mcp", "run", "blender-mcp"] } } }
  ```

  Clients that support MCP bundles (e.g. Claude Desktop) can instead install the `.mcpb` package from the [releases page](https://projects.blender.org/lab/blender_mcp/releases).

- **Registration is not binding.** MCP tools load at session start, so the user must restart the session/agent for `mcp__blender__*` tools to appear. Say so, and offer to proceed headless in the meantime.

## 2. Start Blender's side

Have the user launch Blender (5.1+). The add-on's bridge server **auto-starts by default** a few seconds after launch. If tools still can't connect, Preferences → Add-ons → **MCP** shows any startup error, a **Start/Stop** button and the Host/Port settings (default `localhost:9876`). Then probe again with a read-only tool (`get_objects_summary` or equivalent).

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Add-on won't install / not listed in Get Extensions | Blender older than 5.1 | Update Blender |
| Add-on error: *"Online access must be enabled in the system preferences"* | Blender's online access is off | Preferences → System → Network → **Allow Online Access** |
| `mcp__blender__*` tools absent from session | MCP never registered, or registered mid-session | Work headless, or step 1 + session restart |
| Tools exist but every call fails to connect | Blender closed, add-on missing or disabled, or bridge not started | Step 2 |
| `uv: command not found` when the client launches the server | `uv` not installed | Install per [docs.astral.sh/uv](https://docs.astral.sh/uv/) |
| Server can't reach Blender on a custom port | Add-on port changed but server still on 9876 | Match add-on prefs Host/Port and the server's `BLENDER_MCP_HOST`/`BLENDER_MCP_PORT` env vars |
| Client config with `$HOME` fails | Client doesn't expand variables | Use the absolute path |

For anything deeper: [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/) and the [project wiki](https://projects.blender.org/lab/blender_mcp/wiki/Setup).
