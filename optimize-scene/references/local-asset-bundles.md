# Local asset-bundle conversion: when it does not work

Companion to **optimize-scene** → *Local Asset Bundle Preview*. Start with the **AB** panel of the Explorer's debug menu: it gives per-file verdicts and names what blocks the converter.

- **One model loads raw:** its bundle failed to convert or load. The Explorer log says `asset bundle unavailable (…), loading the raw GLTF instead`.
- **The whole session loads raw GLTFs and the built-in font:** the converter could not start, its manifest could not be fetched, or its port is taken (below). Conversion also depends on a remote feature flag (`alfa-lsd-forced-ab`); with the flag off or unreachable this happens silently.
- **An in-place texture edit does not appear:** rename the GLB (or embed the texture) before suspecting the file. [UNVERIFIED: a texture edited next to an unchanged GLB can keep showing the cached conversion.]

## The port is taken

The converter is the `abgen` sidecar on `127.0.0.1:5147`, a child process the Explorer stops on a normal quit; after a force-kill or crash it can survive.

- Two Explorers on the same scene share one converter. The next launch also adopts a survivor that is the same Explorer build, serves the same scene and reports ready.
- Any other resident (another Explorer build, another scene) blocks the port until it is stopped. Quit that client, or `pgrep -fl abgen`, stop the pid the AB panel names, and relaunch once.
- A surviving `abgen` can also block a Decentraland launcher update, because its files are in use: stop it before updating.

## Flags

- `npm run start -- --asset-bundles` and the `local-ab` deep-link param are still accepted but change nothing: conversion is always on.
- Raw GLTFs on purpose: `npm run start -- -- --lsd-raw-gltf`; a manual launch takes `--lsd-raw-gltf`; Creator Hub: App Preferences → EDITOR → Play Options → **Load Raw GLTFs**, off by default.
