# Cleanup pass: ship only the experience

Players get everything that deploys, and everything in the bundle is public. Work through this list before every publish, from the CLI or the Creator Hub's **Publish**, and when the creator asks to get a scene ready to publish. Report what you found and what you changed; ask before deleting files or moving entities.

- Test and debug switches are off or gone: `TEST_*` / `DEBUG` flags, autoplay or bot modes, cheat keys, objects hung on `globalThis`, capability-test harnesses imported from `main()`. Keep a dev tool only behind `isPreview` (**scene-runtime** → *Scene & Realm Information*).
- Admin commands and hard-coded admin wallet lists exist only where the experience needs moderation, and their checks run on a server (**authoritative-server**), not in the client.
- No dead code paths: alternate `main` files, never-imported modules, template stubs (`src/ui.tsx` beside `src/ui/`: **build-ui** → *Setup (editable)*), and file names that say test (`test-2.ts`) for modules the game runs.
- Static scenery is in the composite: entities created in `main()` or a setup helper with a literal `Transform` and a `GltfContainer` or `MeshRenderer`, and no runtime reason to exist in code (spawned on demand, count set by game state), are candidates to move there by **sdk-scenes** → *How static content gets into the composite*. Offer the move; it changes the scene the creator edits.
- No placeholder content presented as real: a mock leaderboard seeded with invented names, lorem text, "coming soon" buttons that do nothing.
- Every file under `assets/` is loaded by the scene or matched by `.dclignore`: superseded versions (`_v13`, `_v14`), duplicate folders, `*_EVAL_ONLY` or draft exports. Grep the code and `main.composite` for each file name as a first pass; paths built at runtime need the literal-table check in **add-3d-models** (*After any move, rename or re-export*).
- Working folders are in `.dclignore`: `screenshots/`, `scripts/`, `tools/`, `server/` sources, `*.py`, design notes (`../SKILL.md` → *.dclignore*).
- The size pass is done on what remains (`../SKILL.md` → Pre-Deployment Checklist item 6; heavy models and textures: **optimize-scene**).

## Template leftovers

Clear what the templates leave in `scene.json`: a title or description still reading *SDK7 Scene Template*, *template scene with SDK7* or *Empty Scene Template*, an empty description, `contact.name: "SDK"` (put the creator's name, or empty it), and the Creator Hub template's `requiredPermissions` entries `ALLOW_TO_TRIGGER_AVATAR_EMOTE` / `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE`, which a scene ignores (`../../create-scene/references/scene-json.md` → Required Permissions).

In a scene open in the Creator Hub, change the title, description and tags through the editor (**creator-hub-mcp** → `set_scene_settings`, or the creator's Scene settings panel): a hand edit of `scene.json` is overwritten by the editor's autosave. The ignored permissions do no harm: remove them in a `scene.json` edit made while the scene is closed.
