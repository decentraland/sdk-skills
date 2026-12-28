# Bootstrap once, check availability on resume

For scene work, not paper or arithmetic-only exploration. Reuse an existing project bootstrap record; otherwise save a
short `design/bootstrap.md`, your working note. Check only what the current workflow needs.

## First use in this environment

- **Skills and project.** Read `sdk-scenes` and only the relevant topic skills; Creator Hub may already have
  installed/linked them, so do not reinstall because this chat is new. Confirm the intended project, SDK/dependencies and
  build command. Preserve an existing scene; use the SDK creation workflow only when needed.
- **Tools.** Discover the tools actually exposed to this session, including deferred ones. Installed/configured, listed and
  successfully called are three states: for each integration needed now, make a small non-mutating call (project info,
  preview state, a Blender scene read). Blender and other optional services wait until needed.
- **Working path.** Confirm the project returned by the scene tool matches the intended one. Use the selected Hub gateway or
  direct client connection according to its SDK skill; do not require both. Reuse a recent build/smoke result, or build once
  and confirm the scene loads, following the [preview lifecycle](greybox-build.md#preview-lifecycle). Editing, movement and
  visual results are verified during the first relevant task.

**Record** date, project, agent/client route, relevant skill names/location or known version, SDK/dependency identity when
available, successful checks with their evidence, and pending capabilities. **Keep tokens, credentials and copied MCP configs
out of this note.** A manual owner preview is a usable fallback, not agent-controlled verification. Never label the entire
toolset tested from one successful call.

## Before a jam or a requested refresh

Offer one skills refresh during jam preparation if it has not been done; never a gate. Follow the current
[SDK skills README](https://github.com/decentraland/sdk-skills#updating-skills): re-running its install command also fetches
new skills; `skills update` alone does not. Preserve the existing project/global scope, agent targets and Hub-managed links
rather than creating a competing copy. Then rediscover availability, record the refresh and recheck affected integrations.
Updating skills does not upgrade the scene SDK or install/connect Blender and Explorer MCP.

## Return to the project

Compare the current skill/tool inventory with the record and report only useful changes: “SDK skills available; Hub responds
for this project; Explorer not connected — manual preview available.” Do not reload every skill, browse setup docs, reinstall
packages or repeat the build just to resume.

- Before relying on a live integration in a new session, use its cheapest read-only call, or let the first needed read serve
  as that check. Within a session, reuse it until a failure or relevant change.
- Recheck only the affected part after a project/host/client switch, tool, skill or dependency change, restart or error. Hub
  restarts can change its port/token: an authentication failure calls for refreshed connection settings, not scene recreation.
- No retry loop: state the unresolved dependency and offer the available way forward. Never bypass the SDK's protections
  against competing scene writes.

Update the note when something changes. A bootstrap record never replaces smoke after build changes, proves a game mechanic,
or establishes behaviour in other clients.

## Setup references

Only when setup or recovery is needed; read current instructions rather than copying endpoint values into this skill:
[Vibe Coding with AI](https://docs.decentraland.org/creator/scenes-sdk7/getting-started/vibe-coding) ·
[Creator Hub AI Assistant](https://docs.decentraland.org/creator/scene-editor/extend-with-code/ai-assistant). They describe
specific supported clients, not identical MCP support across all DCL clients.
