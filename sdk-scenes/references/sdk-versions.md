# SDK versions and package manager

## Pin the SDK

Both templates (the CLI's and the Creator Hub's) declare `"@dcl/sdk": "latest"` and `"@dcl/js-runtime": "latest"`, and their `.gitignore` lists `package-lock.json`. In a new scene do this right after scaffolding; in an existing one still on `latest`, propose it:

1. Replace each `latest` with the exact installed version (`node_modules/@dcl/sdk/package.json`, `node_modules/@dcl/js-runtime/package.json`). The two are released with the same version and must match: `@dcl/sdk` pins `@dcl/js-runtime` exactly.
2. Rewrite the template's `upgrade-sdk` script to move both together: `npm install --save-dev --save-exact @dcl/sdk@latest @dcl/js-runtime@latest`. The template's version upgrades `@dcl/sdk` alone.
3. Delete the `package-lock.json` line from `.gitignore` and commit the lockfile, so every later install and deploy builds what you tested.

To upgrade a stable scene: `npm install --save-exact @dcl/sdk@latest @dcl/js-runtime@latest`, commit the lockfile and re-test. The Creator Hub's own SDK update also writes an exact version: re-test after it too.

**CI:** install with `npm ci` (it fails without a committed lockfile, which is the point) and run the scene's Node tests (**scene-runtime** → `references/testing.md`) before `npm run build`.

## Package manager

The Creator Hub installs and runs scenes with its own bundled npm and expects a flat `node_modules` with `@dcl/sdk-commands` at the top level; otherwise it cannot open the scene (`Could not find package.json for module "@dcl/sdk-commands"`). npm is the default for scenes. If the user wants pnpm, set `nodeLinker: hoisted` as a top-level key in `pnpm-workspace.yaml` before installing. Switching between npm and pnpm starts from a deleted `node_modules`: a mixed tree shows up as `TS2345` from two `@dcl/ecs` copies and `TS2307 Cannot find module '../ecs'`. Signs that pnpm ran in an npm scene: `pnpm-lock.yaml` or `pnpm-workspace.yaml` (with `allowBuilds: … set this to true or false` placeholders) next to `package-lock.json`, or `.ignored_*` folders under `node_modules/@dcl`. Delete `node_modules`, reinstall with the Creator Hub's npm, and ask before deleting or committing the pnpm files. Keep `@dcl/js-runtime` at exactly the `@dcl/sdk` version (`@dcl/sdk` pins it exactly; a pin to a version not on the registry makes every `pnpm add` fail with `ERR_PNPM_NO_MATCHING_VERSION`).

## Prerelease pins

On a prerelease (`@next`, `auth-server` or a `…commit-xxxx` build), pin `@dcl/sdk` and `@dcl/js-runtime` to the same exact version, or for `auth-server` to the tag (**authoritative-server** → Setup), never to a caret range: a caret range keeps whatever newer build is already installed. If the scene uses `@dcl/asset-packs` (Admin Tools or any Smart Item script), add `"overrides": { "@dcl/asset-packs": { "@dcl/ecs": "<exact sdk version>" } }` with the literal version (a `$@dcl/sdk` reference failed): otherwise its `^7.x` peer range skips the prerelease, npm nests a second `@dcl/ecs`, and the build fails with `TS2322 … IEngine is not assignable`. The literal doesn't follow the `auth-server` tag: when you move the scene to a newer build, update it to the new version. Check with `npm ls @dcl/ecs`: every entry should be `deduped`.
