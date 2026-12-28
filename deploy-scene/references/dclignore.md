# `.dclignore` details

Format, anchoring and the rules that lose assets are in SKILL.md → *.dclignore*.

## Patterns that apply whatever `.dclignore` says

`sdk-commands` appends these after the file's own lines, so a `!` line cannot re-include them, and patterns without a slash match at any depth: `.*`, `node_modules`, `node_modules/**`, `package.json`, `package-lock.json`, `yarn-lock.json`, `build.json`, `tsconfig.json`, `tslint.json`, `export`, `dist`, `thumbnails`, `dclcontext`, `**/*.ts`, `**/*.tsx`, `*.md`, `*.map`, `*.blend`, `*.fbx`, `*.zip`, `*.rar`, `README.md`, `Dockerfile`.

The scene templates' own `.dclignore` also lists `src`: only the compiled `bin/index.js` runs.

## Common additions

```
*.blend1
*.psd
*.kra
*.xcf
*.csv
*.xlsx
/drafts
/concept-art
/reference
```

Folder names are anchored to the root, so an asset folder deeper in the tree with the same name (`assets/reference/`) still uploads.

- **Ignore folders and globs, not long file lists.** The preview re-walks the project and tests every file against every pattern on each content request. A list of about 1,330 single files took that from about 0.5 s to 6 s, and with asset bundles on, every wearable and emote lookup then timed out with a 502.
- **A JSON file that code `import`s is bundled into `bin/index.js`**, so the file itself can be ignored. The import needs `"resolveJsonModule": true` in `tsconfig.json`'s `compilerOptions`: the template doesn't set it, and the build's type check then fails with `TS2732`, which stops build, deploy and the Creator Hub's Publish (`start --watch` only prints it).

## What the Creator Hub does

- When it creates a scene and before each publish, it adds `cursor.config` and `cursorignore` (editor files the scene templates ship) and `assets/terrain/src` (the terrain tool's editing data) to `.dclignore`, and clears a leftover *Empty Scene Template* description before publishing. **For a CLI deploy of a scene with terrain, add `assets/terrain/src` yourself.**
- The creator can edit the list from Local Assets: files left out are greyed, and right-click offers **Leave out when publishing** / **Include when publishing**.

## Is a file served?

The preview serves the same file set a deploy uploads, so an excluded asset does not exist for the running scene: an excluded `_emote.glb` makes `triggerSceneEmote` resolve `false` and the emote simply does not play. If `.dclignore` has `!` lines, grep it for the asset's path first.

With the preview running: `curl -s -X POST http://127.0.0.1:8000/content/entities/active -H 'Content-Type: application/json' -d '{"pointers":["0,0"]}' | grep -i <file name>` (put the scene's base parcel in `pointers`). `sdk-commands start` takes the first free port from 8000 up, so a second preview, or the Creator Hub's while one is already running, sits on 8001 or higher: use the port from the preview URL it printed.
