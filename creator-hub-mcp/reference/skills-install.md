# Where the skills come from: installs, updates and the four left out

## The two copies the Hub manages

Leave both to it.

- **App-linked cache (embedded assistant).** Before an assistant turn the Hub downloads `decentraland/sdk-skills` **main** into a per-user cache and **symlinks** it into the open scene as **`.claude/skills`** and **`.agents/skills`** (gitignored). If the scene already has a real `skills` directory, each skill is linked individually and names the scene already has are skipped.
- **Scene-local install (any agent).** On every scene open the Hub compares the scene's `skills-lock.json` with `decentraland/sdk-skills` main.
  - A scene with no Decentraland skills gets *"This scene doesn't have the Decentraland AI skills"* with **Install** (on every open; dismissal is not remembered); an outdated one gets *"AI skills update available for this scene"* with **Update**.
  - Both remove the Hub's symlinks and write real `.claude/skills/` and `.agents/skills/` folders and a `skills-lock.json` the creator can commit. They run `npx --yes skills@1.7.4 add decentraland/sdk-skills --skill <every skill except the four below> --agent claude-code codex -y` with the Hub's bundled Node, and end on *"AI skills are up to date"* or *"Could not install the AI skills"*.
  - The **Scene Dependencies** app setting drives it: *Notify me of new version updates* (default) shows the toasts, *Auto-update all my scenes* installs or updates silently, *Do nothing* skips the check.
  - Patch rules for skills you change in a scene: **sdk-scenes** → Individual Skills.

## From an external client

Started in the scene folder, use whichever copy is there. Elsewhere (another working directory, a client that reads skills from its own folder), install them yourself: `npx skills add decentraland/sdk-skills --all`. Re-run the same command to update; `npx skills update` only refreshes skills already present and misses newly added ones. Per-skill installs: the repo [README](../../README.md).

## The four skills left out

`create-scene`, `deploy-scene`, `deploy-worlds` and `migrate-sdk6-to-sdk7` are denylisted in both Hub-managed copies: the Creator Hub owns scaffolding and publishing through its own UI, and it is SDK7-only.

- **App-linked cache:** each ships **without its `SKILL.md`**, so it never triggers but its other files stay resolvable (`create-scene/references/`, `deploy-scene/references/deploy-cli.md` and `creator-hub-publish.md`, `migrate-sdk6-to-sdk7/references/`). `deploy-worlds`, which has nothing but `SKILL.md`, is skipped entirely.
- **Scene-local install:** all four are left out, references included, until the next embedded-assistant turn links the cache's reference-only copies beside it. Read a `../create-scene/references/…` link that does not resolve from the GitHub repo. One the creator installed into the scene themselves stays and keeps updating.
- **A manual `npx skills add` install is not denylisted:** all four are available there. An external session in a Hub-managed folder installs them user-level, not into the symlinked folder: `npx skills add decentraland/sdk-skills --skill deploy-worlds -g`.
- **Short path for a World:** add `worldConfiguration.name` to `scene.json`, then `npx @dcl/sdk-commands deploy --target-content https://worlds-content-server.decentraland.org`; the rest is in **deploy-worlds**. If the World already holds other scenes, add `--multi-scene`: without it the CLI deletes them. Never confirm that prompt or pass `--yes` without the user's approval.
