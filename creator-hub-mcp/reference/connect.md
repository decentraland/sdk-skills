# Connecting an external agent to the Creator Hub MCP

For sessions that are **not** the Creator Hub's own AI assistant (that one is pre-wired): Claude Code in a terminal or VS Code, Codex, Cursor, Claude Desktop, Gemini CLI, any MCP client that speaks Streamable HTTP with a custom header.

Connecting gives you the **tools**, not the **skills**: [`skills-install.md`](skills-install.md).

## How outside access works

**Opt-in, off by default:** Settings > AI > **Allow other AI apps to edit your scenes**, separate from *Enable AI Assistant*. While it is on, the Hub keeps two files current:

| | `<scene>/.mcp.json` | `<userData>/mcp-server.json` |
| --- | --- | --- |
| For | Claude Code's project scope, in the scene **open in the editor** | Any client: `{ "url", "token", "pid", "startedAt", "version" }` |
| Written | On scene open, and when access is granted with a scene open. Never over a creator's own `.mcp.json` (anything other than a single `creator-hub` entry on `http://127.0.0.1:…`) | When access is granted, and at Hub start while the setting is on; scene open or not |
| Removed | When the scene closes, access is turned off, or the Hub quits | When access is turned off or the Hub quits |
| After a Hub crash | Left behind until that scene is opened again. No `pid`: it is live only when its `url` and token match a live `mcp-server.json` | Left behind: check `pid` |

- **Tokens:** outside agents get their own, separate from the assistant's. Turning access off drops it and closes every outside session at once (later calls get `401`); turning it on mints a new one. Port and token also change on every Hub launch, but not when a scene is closed and reopened.
- **An agent can ask for access** by creating `<userData>/mcp-server.request` (any content). Access off → the creator gets a notice with **Allow** / **Don't allow** that stays until answered, and only **Allow** turns the setting on. Access already on → the Hub rewrites `mcp-server.json`. A request made while the Hub is closed is handled at its next start.
- **The tools follow the editor.** With the Hub running and no scene open, the server is up and `mcp-server.json` exists, but every tool answers `No scene is open.`

## Connect — try these in order before asking the user

**Never print, echo or paste the token into chat, a log or a commit.** Read it from the file inside the command that uses it (command substitution or an env var) and send the command's stdout to `/dev/null` when it might echo headers.

| OS | `<userData>` |
| --- | --- |
| macOS | `~/Library/Application Support/creator-hub` |
| Windows | `%APPDATA%\creator-hub` |
| Linux | `~/.config/creator-hub` (`$XDG_CONFIG_HOME` if set) |

Scenes are elsewhere: `~/Decentraland/Scenes` on every OS, unless an older install keeps `<userData>/Scenes` or the user picked a folder.

```bash
F="$HOME/Library/Application Support/creator-hub/mcp-server.json"   # path per OS: table above
```

### Step 1 — `<scene>/.mcp.json` (Claude Code in the scene folder)

- **Session started in the scene folder after the file was written:** nothing to do; the tools are `mcp__creator-hub__*`. An interactive Claude Code may ask once to approve the project's MCP servers (Claude Code's prompt, not the Hub's).
- **Session started before the file existed** (scene opened later, access granted later, Hub restarted): Claude Code binds servers at session start. Ask the user for one action: `/mcp` menu → `creator-hub` → reconnect (terminal), `/mcp reconnect creator-hub` (VS Code extension), or a new session. Nothing to copy.
- Leave the file alone: no hand edits, no commits (it is gitignored, and never deployed).
- **No `.mcp.json` although the scene is open:** access is off (go to step 3), or the scene has a `.mcp.json` of the creator's own (go to step 2).
- **A `.mcp.json` whose `url` and token differ from a live `mcp-server.json`, or no live `mcp-server.json` at all:** a crashed Hub's leftover, not proof the scene is open. Go to step 2.

### Step 2 — `<userData>/mcp-server.json` (any client, any working directory)

Check the file is live before using it:

```bash
node -e 'const j=require(process.argv[1]);try{process.kill(j.pid,0);console.log("live",j.url,"Hub",j.version)}catch{console.log("stale: Hub pid",j.pid,"is gone")}' "$F"
```

This is safe on Windows too; Python's `os.kill(pid, 0)` is not (there signal 0 is `CTRL_C_EVENT`). No `node` on PATH: use the Hub's bundled one (main skill → Gotchas).

**Claude Code** (from a folder other than the scene, or a scene with its own `.mcp.json`):

```bash
claude mcp remove creator-hub -s local >/dev/null 2>&1   # drop a stale entry
claude mcp add --transport http --scope local creator-hub \
  "$(node -p 'require(process.argv[1]).url' "$F")" \
  --header "Authorization: Bearer $(node -p 'require(process.argv[1]).token' "$F")" >/dev/null
```

- Always pass `-s local` to `remove`: without a scope it deletes from whichever scope has the name, which in the scene folder is the Hub's `.mcp.json`.
- In a scene folder that has the Hub's `.mcp.json`, skip this: a local `creator-hub` shadows the file the Hub keeps current, and after the next Hub launch it is a dead token that wins (`401`).
- Then one `/mcp` reconnect or a new session, as in step 1. Clean up later with `claude mcp remove creator-hub -s local`.

**Codex CLI** (≥ 0.148 speaks HTTP MCP natively): the token goes through an env var Codex reads from its own process, so a running Codex needs a restart:

```bash
export CREATOR_HUB_MCP_TOKEN="$(node -p 'require(process.argv[1]).token' "$F")"
codex -c "mcp_servers.creator-hub.url=\"$(node -p 'require(process.argv[1]).url' "$F")\"" \
      -c 'mcp_servers.creator-hub.bearer_token_env_var="CREATOR_HUB_MCP_TOKEN"'
```

The same two keys can live in `~/.codex/config.toml` under `[mcp_servers.creator-hub]`.

**Cursor, Claude Desktop, other JSON clients:** write the URL and token into the client's own MCP config in the *Client config shape* below, in an entry you can overwrite (the values rotate), and restart the client. In a scene folder, `.cursor/mcp.json` and `.gemini/settings.json` belong to the embedded assistant, which rewrites its `creator-hub` entry on its own turns: register an outside Cursor in `~/.cursor/mcp.json` instead. [UNVERIFIED: how Cursor resolves a `creator-hub` name defined in both the global and the project file.]

**Gemini CLI**, `settings.json`: `httpUrl`, not `url`, and it expands `$VAR` in header values:

```json
{ "mcpServers": { "creator-hub": {
  "httpUrl": "http://127.0.0.1:<PORT>/mcp",
  "headers": { "Authorization": "Bearer $CREATOR_HUB_MCP_TOKEN" },
  "trust": true
} } }
```

### Step 3 — neither file: request access

```bash
touch "$HOME/Library/Application Support/creator-hub/mcp-server.request"   # per-OS <userData>
```

Windows PowerShell: `New-Item -ItemType File -Force "$env:APPDATA\creator-hub\mcp-server.request"`.

Then tell the creator: *"Creator Hub will ask whether an AI app may see and change your open scene. Click **Allow**."* Poll for `mcp-server.json` (a few seconds apart), then step 1 or step 2. Still missing after the creator answered: they chose **Don't allow** or the Hub is not running; ask, and do not re-request in a loop. No `<userData>` folder at all means the Creator Hub was never run on this machine.

### Step 4 — last resort: the Settings snippet

For a client that cannot read files on this machine. With the setting on, Settings > AI shows a read-only JSON snippet with **Copy configuration**; the creator pastes it into the client's config.

## Client config shape

Streamable HTTP, not stdio: the server lives inside the running Creator Hub. This is also the shape of the Settings snippet; key names vary per client.

```json
{
  "mcpServers": {
    "creator-hub": {
      "type": "http",
      "url": "http://127.0.0.1:<PORT>/mcp",
      "headers": { "Authorization": "Bearer <TOKEN>" }
    }
  }
}
```

## Probe and failure diagnosis

```bash
curl -s -m 2 "$(node -p 'require(process.argv[1]).url' "$F")" -X POST \
  -H "Authorization: Bearer $(node -p 'require(process.argv[1]).token' "$F")" \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}'
```

| Result | Meaning |
| --- | --- |
| `serverInfo` with `"name":"creator-hub"` | Up; register or reconnect your client. |
| `401 Unauthorized` | Token from an earlier Hub launch, or access was turned off and maybe on again. Re-read `mcp-server.json` and re-register; with the Hub's `.mcp.json`, reconnect (`/mcp`) so Claude Code re-reads it, and look for a local-scope `creator-hub` shadowing it (`claude mcp get creator-hub`). No `mcp-server.json`: access is off, step 3. |
| connection refused | Hub not running, or restarted on a new port. A `mcp-server.json` whose `pid` is dead is the same case. |
| Tools bind but answer `No scene is open.` | The creator is on the scene list or closed the scene. Ask them to open it; no reconnect needed. |
| `No editor window is open.` | The Hub's main window is gone. Ask the creator to bring the Creator Hub window back (or restart it), then re-read the files. |

The probe is only for diagnosing a connection. Driving the scene, batches included: main skill → Workflow → *Drive the scene through the bound tools*.

## Settings > AI

| Control | Note |
| --- | --- |
| **Enable AI Assistant** | Master switch for the embedded assistant, on by default. It runs the user's installed CLI with full access to their machine. |
| **Bill this to an API key instead** | Off by default. Uses `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `CURSOR_API_KEY` / `GEMINI_API_KEY` from the environment rather than the signed-in subscription. |
| **Connect** (accordion) | One row per provider, **Connected** or **Sign-in needed**. Only a **Codex** that the Creator Hub installed gets in-app **Sign in** / **Sign out**; the others sign in from a terminal, and each row's **Via Terminal** section gives the commands. On *Sign-in needed*, log out and in again (`claude auth logout` / `claude auth login`, `codex logout` / `codex login`, `cursor-agent logout` / `cursor-agent login`, or in `gemini`: `/auth logout`, `/auth login`), then **Recheck** and resend the message. |
| **Allow other AI apps to edit your scenes** | Outside access, off by default. |

- The assistant's Claude, Codex, Cursor and Gemini all get the scene tools with the assistant's own token. Files the Hub writes into a scene folder for them (`.cursor/mcp.json`, which holds the token literally, and `.gemini/settings.json`) are the Hub's: do not commit or hand-edit them.
- **The renderer switch is in Settings > Editor** (*Scene renderer*, **Use the Bevy renderer**, on by default). The UI Editor is always on (**build-ui**), gated only by the scene's SDK version.
- **Out-of-date CLI warning** (*"Your Claude CLI (vX) is out of date…"*): the minimum is Claude CLI **2.1.251**. The fix is `claude update` in a terminal, not anything in the Creator Hub.
