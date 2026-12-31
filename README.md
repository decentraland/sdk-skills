# Decentraland SDK Skills

AI coding skills for building [Decentraland](https://decentraland.org) scenes with SDK7. These skills provide context and guidelines for AI coding assistants (Claude Code, Cursor, Codex, Cline, Windsurf, and others) to help you create, extend, and deploy Decentraland scenes.

## Quick Start

Install all skills with a single command:

```bash
npx skills add decentraland/sdk-skills --all
```

This installs the `sdk-scenes` entry-point skill (behavioral guidelines, the composite-first rule, and an index of all topic skills) along with every individual topic skill it references.

You can also install individual topic skills if you only need specific areas:

```bash
npx skills add decentraland/sdk-skills --skill sdk-scenes
npx skills add decentraland/sdk-skills --skill create-scene
npx skills add decentraland/sdk-skills --skill add-3d-models
```

Or run the command without flags to pick skills interactively:

```bash
npx skills add decentraland/sdk-skills
```

## Updating Skills

To update your installed skills — including downloading any new skills added to this repository since you installed — re-run the install command:

```bash
npx skills add decentraland/sdk-skills --all
```

Don't use `npx skills update` for this: it only refreshes skills you already have installed, so it won't download newly added skills.

If a skill named `decentraland-sdk-skills` is also installed, it is the single-bundle version this repository shipped from April to July 2026. Neither command removes or updates it, and its facts are out of date, so remove it: `npx skills remove decentraland-sdk-skills` (add `-g` if it was installed globally).

**In the Creator Hub** you don't need to run anything: when you open a scene, the Hub checks its `skills-lock.json` against this repository and offers **Install** (scene has no skills yet) or **Update** (some are out of date), following the *Scene Dependencies* setting (*Auto-update all my scenes* installs silently, *Do nothing* skips the check). It installs every skill except `create-scene`, `deploy-scene`, `deploy-worlds` and `migrate-sdk6-to-sdk7`, whose flows the Hub handles itself, into the scene's `.claude/skills/` and `.agents/skills/`.

`npx skills` records every installed skill and its source repository in `skills-lock.json` next to the skills folder; read it before guessing where a skill came from. Skills that were part of the earlier OpenDCL context package are now maintained here, so a skill missing from this repo's table was never in it rather than removed.

## Available Skills

| Skill | Description |
|-------|-------------|
| `sdk-scenes` | **Entry point.** Agent behavioral guidelines, composite-first rule, and index of all topic skills. |
| `create-scene` | Scaffold a new SDK7 scene project (scene.json, package.json, tsconfig, index.ts), and the scene.json field reference for editing an existing scene. |
| `add-3d-models` | Add 3D models (.glb/.gltf) with GltfContainer — positioning, scaling, colliders, visibility. Free catalogs: 5,700+ OpenDCL models and the Creator Hub asset packs. Also authoring/editing custom models by driving Blender (headless or MCP). |
| `add-interactivity` | Event-driven interactivity — pointer events, triggers, raycasts. |
| `advanced-input` | System-level input polling and player movement control. |
| `advanced-rendering` | Billboard, TextShape, PBR materials, video materials, avatar textures. |
| `animations-tweens` | GLTF model animations with Animator, SDK tweens for position/rotation/scale. |
| `audio-analysis` | Real-time amplitude and frequency data from audio sources to drive reactive visuals. |
| `audio-video` | Sound effects, music, audio streaming, video players, and the live stream / DCL Cast module (`@dcl/sdk/cast`). |
| `authoritative-server` | Build multiplayer servers and diagnose deployed scenes with log search, bounded live tail, executions and resource metrics. |
| `avatar-animations` | Find or author avatar animations (scene emotes): built-in emotes and the Creator Hub Avatar Animations pack first (catalogued with previews), then custom clips in Blender on the official Decentraland rig — posing, export to `*_emote.glb`, verification, upper-body masks. |
| `build-ui` | 2D screen-space UI with React-ECS (JSX) — HUDs, menus, dialogs, toasts, sliders. Editable in the Creator Hub's UI Designer by default; free-form coded UI for data-driven corner cases. |
| `camera-control` | Camera mode detection, cinematic camera, virtual cameras. |
| `composites` | Composite file format reference for static scene content. |
| `creator-hub-mcp` | Edit the scene open in the Creator Hub live through its MCP server (entities, components, Smart Items, scripts, scene settings, preview) — preferred over hand-editing `main.composite`. Includes how to connect Claude Code, Cursor, Codex, etc. |
| `dcl-gdd` | Design a game or experience with the creator — brainstorm, core loop, audience, retention, mobile, scope — and write or revise a GDD. Pairs with `dcl-prototype`. |
| `dcl-prototype` | Small playable prototypes and greyboxes that answer a design question; owner self-tests and registered experiments with recorded verdicts. Requires `dcl-gdd`. |
| `dcl-one-explorer-web` | Drive a running dcl-one Explorer (the Bevy-based client) through its console (loopback token and port, or the web page) to test, screenshot, move, click and debug a scene in-world; maps the Unity MCP tool names to console lines. |
| `deploy-scene` | Deploy scenes to Genesis City (LAND-based). |
| `deploy-worlds` | Deploy scenes to Worlds (personal 3D spaces). |
| `fonts` | Built-in fonts and custom fonts (`fontSrc`: a `.ttf` or a Google Fonts family name) for 3D and UI text — client support, licensing, testing. |
| `htn-npcs` | Design, write, review and debug HTN behaviour domains; integrate facts/actions and test individual or cooperating NPCs with the HTN module. |
| `lighting-environment` | Point and spot lights, shadows, light budgets, skybox time and day/night cycles, custom sky texture, sky colors, clouds, stars, sun color/intensity/direction, fog color and density. |
| `migrate-sdk6-to-sdk7` | Port legacy SDK6 scenes (decentraland-ecs) to SDK7 — ECS conceptual shift, API mapping, worked 2048 example. |
| `multiplayer-sync` | Peer-to-peer multiplayer using CRDT networking. |
| `nft-blockchain` | NFT display and blockchain/crypto interactions. |
| `npc-navigation` | Ground NPC navigation with navcat or patched Detour: bake a level, handle changing geometry and traversal, recover blocked moves, and test or compare routes. |
| `npcs` | NPC appearance, dialogue and simple behavior with the NPC Smart Item, AvatarShape or SDK bodies; routes HTN planning to `htn-npcs` and pathfinding to `npc-navigation`. |
| `optimize-scene` | Performance optimization, scene limits, best practices. |
| `particle-system` | Particle effects — fire, smoke, sparks, snow, rain, magic, fireworks. |
| `player-avatar` | Player position, profile, avatar customization, scene wearables, attachments, nametag plates. |
| `player-physics` | Physics forces — impulses, knockback, continuous forces. |
| `promote-scene` | Audience-first marketing kit for a scene — names who the game is for and which communities they are in (sources and assumptions shown on the page), then post copy for X, Instagram, named subreddits and YouTube Shorts (each venue in its own language), logo, stills taken in the running game or renders of the scene's own models, key art, quote cards, footage shot list, a first-20-players plan with a stop rule, and an offline kit page; brings an existing kit up to date after a deploy or redesign; on request, an event's listing and its posts, a Remotion-cut video for one footage post or Short, from real playthroughs first, then gameplay it records itself in the Explorer, Blender clips or stills. |
| `report-sdk-issue` | Report SDK/engine bugs and limitations to the Decentraland team before working around them (asks for consent once per scene). |
| `scene-feedback` | Help creators choose playtest questions and timing, organize test rounds, review the plan, then integrate in-game surveys or player-opened forms; verify and analyze collected CSV responses. |
| `scene-retro` | Retrospective of a scene's build sessions: turns real mistakes, failed first attempts and owner corrections into evidence-backed improvements to these skills. Read-only; saves a report. |
| `scene-runtime` | Cross-cutting runtime APIs — async work, HTTP, messaging, observables. |
| `script-components` | Script component classes for the Creator Hub. |
| `smart-wearables` | Smart wearables: `wearable.json` schema the Builder accepts, the 3 MB limit, preview vs published behavior, what other players see (emote props yes, scene code and sound no), multiplayer limits, pack and upload. |
| `unity-explorer-mcp` | Iterate on a scene against a running Decentraland Explorer through its MCP automation server — screenshots, movement, logs, performance. |
| `wearables` | Wearable files: official base meshes, category limits, skinning, texturing, glTF export and verification, thumbnail, body-shape representations, Builder upload. |

## What Are Skills?

Skills are markdown files that give AI coding assistants the context they need to write correct code for specific frameworks and platforms. They're installed using the [Vercel Skills CLI](https://github.com/vercel/skills) and work with any AI tool that supports `.cursor/skills`, `.claude/skills`, or similar conventions.

## Contributing

The source of truth for these skills is maintained in the [sdk-skills](https://github.com/decentraland/sdk-skills) repository. To contribute improvements, please open a PR there.

The `sdk7-test-scenes` HTN scene (`96,-11-htn-planner`) is covered by `htn-npcs`.
Ground Navigation Lab (`95,-11-ground-navigation`) is covered by `npc-navigation`.
When syncing either source, update its existing skill and versioned references.

The skill scripts have tests. Run them with `node --test 'tests/*.test.mjs'` (Node 18 or later).

Write each `SKILL.md` frontmatter `description` as one double-quoted line (`description: "..."`, with any inner `"` as `\"`). The skills CLI parses the frontmatter as strict YAML and silently skips a skill it cannot parse, and an unquoted description that contains `: `, ` #`, or starts with a YAML indicator fails that parse. `tests/skill-frontmatter.test.mjs` checks every skill for this.

## License

See [LICENSE](./LICENSE).
