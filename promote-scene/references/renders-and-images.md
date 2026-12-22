# Stills, renders, key art, logo and composition

Two sources for the kit's pictures. **In-world stills** are the default whenever an Explorer preview of the scene can run: they are the game itself, avatars and effects included, and each takes seconds. **Blender renders** make the key art, and the stills too when no Explorer is available.

## In-world stills (`capture_play.py still`)

The scene must be running in an Explorer with its MCP server on; follow **unity-explorer-mcp**'s intent and launch gates before starting or touching one, and ask first if the creator is playing in it. The script talks to that server over HTTP, so it works whether or not the Explorer tools are bound in the session.

1. Copy `{baseDir}/scripts/capture_play.py` and `{baseDir}/scripts/takes.example.py` (as `takes.py`) into `promote/tools/` **before** the preview starts, or keep them in a folder outside the scene: any write under the scene folder restarts the scene.
2. In `takes.py`, write `STILLS = {"<name>": fn}`: one function per signature moment. Each `fn(ex)` only puts the player and the camera there (`ex.move_to`, `ex.camera_pose(x, y, z, look=…, fov=35)` for a framed shot, a `time.sleep` for the moment to arrive); the script takes the picture. `begin(ex)` clears the title card first, as for video takes.
3. **Look at the avatar first, and ask**: take one still with the player in frame and read it. If the wearables do not fit the game, stop and ask the creator before the rest (the avatar check in `{baseDir}/references/video-capture.md`).
4. `python3 promote/tools/capture_play.py still` writes `$CAPTURE_OUT/stills/<name>.png` (default `<scene>/../capture/stills/`), one lossless frame, about 0.3 s each (measured 2026-11-27, Apple Silicon). The frame is the window scaled to at most 1920 wide, the screenshot tool's ceiling: a 16:9 window or display gives 1920×1080, a 16:10 laptop display 1920×1169, so pass `--crop` to centre-crop every still to 16:9, the size the Foundation asks for. The script prints each size and flags a small one. **Read every PNG**, fix the framing in `takes.py`, retake by name (`still gate13`).
5. On the last run add `--to-kit`: every still `STILLS` names that has a PNG, from this run or an earlier one, is copied to `promote/images/screens/` (so `still gate13 --to-kit` retakes one and delivers the set). List them in `posts.json` `images` like any other image; `quote_cards[].render` and `keyart` accept them too (the composer cover-crops to each size).

Frames are world-only: no HUD and no scene UI. `--hud` keeps the interface, for a picture that is about it. **`still` hides every avatar's nametag for the run** (`set_nametags`, restored at the end; `--nametags` keeps them), which should leave no nameplate in a frame (not yet measured: read the frame). With nametags on, the player's nameplate shows in third person and not under a free-camera pose (measured 2026-11-27, with and without `--hud`). One U press followed by `--hud` keeps the game's HUD without the platform UI (`{baseDir}/references/video-capture.md` > Hide the platform UI). The script returns the camera to third person before each still; after a free-camera still it keeps that direction until a `move_to(look=…)` turns it. The rules for moving the player, cheats and dev overlays are the video ones: `{baseDir}/references/video-capture.md` > rung 2.

What these stills cover: every signature moment the player can reach, NPCs and other `AvatarShape`s, particles, tweens, UI moments. What they do not: a clean hero plate with room for the title (key art, below) and the Foundation's "people playing, no overlays" screenshot with real players in it: it needs other people in the world, which only the creator can bring, so it goes on the shot list for them (`capture_play.py still` can take it from their Explorer while they play).

## Blender renders

Use for key art, and for the stills when no Explorer can run (no desktop client on this machine, the creator is using it, the scene does not load). Say in the README which source each image came from.

All commands run from the scene root. `B=/Applications/Blender.app/Contents/MacOS/Blender` (macOS; Windows `"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"`; Linux `blender`; or find the binary as in `{baseDir}/../add-3d-models/references/blender-authoring.md`). Needs **Blender 4.2 or newer**: clip mode uses the EEVEE that shipped in 4.2 (the script picks `BLENDER_EEVEE_NEXT` on 4.2–4.5 and `BLENDER_EEVEE` on 5.x by itself). Tested with Blender 5.1 and Pillow 12.

## Render framework (`promote/tools/render_shots.py`)

| Command                                                      | Output                                     | Settings                              |
| ------------------------------------------------------------ | ------------------------------------------ | ------------------------------------- |
| `$B -b -P promote/tools/render_shots.py -- preview [shot …]` | `images/preview/<shot>.png`                | 480 px, 12 samples (seconds per shot) |
| `$B -b -P promote/tools/render_shots.py -- final [shot …]`   | `images/renders/<shot>.png`                | 1600 px square, 128 samples           |
| `$B -b -P promote/tools/render_shots.py -- keyart preview`   | `images/preview/<KEYART_SHOT>_<w>x<h>.png` | ¼ size, 12 samples                    |
| `$B -b -P promote/tools/render_shots.py -- keyart`           | `images/keyart/<KEYART_SHOT>_<w>x<h>.png`  | `KEYART_SIZES`, 160 samples           |
| `$B -b -P promote/tools/render_shots.py -- clip preview <shot>` | `images/preview/<shot>_clip.mp4`      | 640×360, EEVEE, `CLIP_SECONDS` (6 s) at 30 fps |
| `$B -b -P promote/tools/render_shots.py -- clip <shot …>`    | `clips/<shot>.mp4`                         | 1920×1080, EEVEE 16 samples (`CLIP_SAMPLES`), same length; shot names required; opt-in, for post videos only (`{baseDir}/references/video-posts.md`) |

Measured on Apple Silicon (Metal + CPU)

The whole-interior case is the common one for Creator Hub scenes (one big GLB, the scene's own lamp rig reproduced). Plan on 2–3 minutes per final and split the pass into one or two shots per command, or background it. Run one Blender process at a time: two or three Cycles renders of a large outdoor region side by side crashed the creator's machine twice and the key-art plate alone took three hours (owner report, 2026-11-06). Each `RENDERED` line reports its seconds, so time the first final before launching the rest; `TIME_LIMIT` in the script caps every Cycles still, so a runaway shot stops and prints its time instead of holding the machine.

Helpers (edit only the per-scene settings and the `SHOTS` section):

- `reset(aspect=1.0, exposure=-0.7)`: factory-empty scene, Cycles with denoising, AgX "High Contrast", near-black world. Tries the Cycles GPU backends in turn (METAL, OPTIX, CUDA, HIP, ONEAPI), asks each for its own device list, uses the first one that lists a GPU of its kind and prints the backend and device; otherwise it says it is rendering on CPU.
- `haze(density)`: world volume scatter for visible light shafts. Use 0.02 for subtle, 0.05–0.07 for thick.
- `load(path, at, rot=0, scale=1, align_long_x=False, anchor='bottom')`: imports a GLB under an empty and **normalises it by its world bounding box**, so its footprint centre sits at `at` on the floor whatever the GLB's origin is. `align_long_x` first turns long pieces (walls, benches, counters) so they run along X. Relative paths resolve under `MODELS` (`assets/Models`). Absolute paths work for asset-pack items elsewhere in `assets/`.
- `room(floor, wall, ceiling, tile=8, back_y, centre_wall, ceiling_z=6)`: 3×3 floor tiles at −tile/0/+tile, a three-piece back wall, an optional ceiling row.
- `light_area`, `light_point`, `camera(target, az, el, dist, lens, fstop)`, `text(...)` (emissive 3D text for boards and signs the scene fills at runtime), `render(name)`.
- **Clip mode** reuses the same shot function unchanged: `reset()` switches to EEVEE and a 16:9 frame, `camera()` remembers its pose, and `render()` keyframes that camera from the pose to pose + `CLIP_MOVE` (`dolly` as a fraction of `dist`, `orbit` and `rise` in degrees; per-shot overrides in `CLIP_MOVES`) and writes H.264 through Blender's own encoder (`media_type = 'VIDEO'` on Blender 5). Cycles-only tricks still work (EEVEE reads the same materials and lights, world volume haze included), but a mix-shader glass rebuilt for Cycles may look different: preview first.
- Blender 5.1 prints a `DeprecationWarning` for `Material.use_nodes` from `text()`. It is harmless until Blender 6.
- Blender coordinates: X right, Y away from the camera at `az=0`, Z up. These are not DCL axes, which does not matter here because nothing goes back to the scene.

## Building a shot

0. **Reuse the scene's own render tooling first.** Some projects ship a Blender kit with a preview or hero renderer (The Horseman's Night: `tools/blender/kit/render_preview.py` with ready-made vignettes, island layouts, rigged characters, lights per model and a night sky; `render_hero.py` builds its thumbnail). Import those modules from `promote/tools/render_shots.py` (`sys.path.insert(0, <kit dir>)`), keep this script's modes, `camera()` pose, `render()` and the clip animation, and compose shots from the kit's vignettes. That run went from an empty folder to eight previewed shots in about 15 minutes, with the game's exact look. Watch for moved sources: that kit loaded `.gltf` from a folder that no longer existed, and its tinted models only had textures in the packed `.glb`, so the promote script loads `assets/models/<name>.glb` instead (magenta models in a preview mean a missing texture).
1. **One shot per signature moment** from the design (the creature, the key checkpoint, the shop, the big set piece, one intimate detail). 4–6 by default.
2. **Build a small room from the scene's own kit pieces** (floor tiles, walls, a lit ceiling) so the render looks like the game. Props on a void look like an asset store.
3. **Centre a floor tile on the origin** (the 3×3 grid at −8/0/+8 for 8 m tiles). An even grid puts a tile seam through the middle of every shot.
4. **Doorways go in the centre wall slot** (`centre_wall=`). A doorway piece stacked in front of a plain wall shows a wall where the opening should be and hides whatever stands behind it.
5. Use one focal object, set dressing at different depths, and a camera at eye height or lower (`el` 3–15°) with DOF on (`fstop` 2–4).
6. Fill runtime-only content (departure boards, names, scores) with `text()`, using generic values only, never a real player's name.

## Lighting recipes (horror look, adapt per genre)

- **Fluorescent overhead**: `light_area((0,0,5.9), energy=300–750, size=(7,0.6))`, warm white.
- **One coloured accent**: a red or green `light_point` (energy 120–900) off to one side, or at a doorway. One accent per shot.
- **Silhouette**: a strong `light_area` _behind_ a doorway, facing the camera (`rot=(radians(90),0,0)`, energy ~2000–4000, size 6×5), plus haze. A low-poly creature reads as a clean, scary shape. Lit from the front it looks like a low-poly model.
- **Cold transit**: blue points (0.35, 0.55, 1.0) down a corridor, a bright warm area light at the far end.
- **Darker look**: lower `exposure` in `reset()`. Prefer this to removing lights.

## Verify before the final pass

Read every preview PNG (combine them into one contact sheet with Pillow if there are many). Check for: models on their side or backwards (fix `rot` / `align_long_x`), walls blocking the subject, the subject cut off, a seam through the middle, too dark or blown out, empty frames. Fix, preview again, then go final. Read the finals too.

## What cannot be rendered

`AvatarShape` entities (NPCs, copies of the player, the player) are assembled from wearables at runtime in the Explorer. There is no GLB. Take them as in-world stills, or route them to footage. Effects that exist only at runtime (`ParticleSystem`, `Tween` motion, video screens, UI) render as nothing or as a static mesh. Pick other moments for stills.

## Key art

- **Reuse first**: if the scene's thumbnail or cover (`display.navmapThumbnail`, or a cover script in `design/tools/`) is a good image **without text**, put it in `keyart` in `posts.json`. `compose_social.py` centre-crops it to each size. If the cover has its title baked in, re-render it without the title (the Eeireport kit exec'd its `design/tools/cover.py` up to the title block, then rendered several sizes), or use a shot.
- **Rendered**: set `KEYART_SHOT` to a shot framed **with empty space for the title** (raise the camera target or lower the elevation so the subject sits low in frame). Run `-- keyart preview`, read it, then `-- keyart`.
- The wordmark goes inside the central ~60 % so 16:9, 1:1, 4:5 and 9:16 crops keep it. It must not cross the subject. Move it with `keyart_logo_y` (0.25–0.75) and check the result.
- The Worlds thumbnail limits (16:9, ≤ 1,048,576 bytes) apply only to the scene thumbnail. Social images have no such cap here, so keep them as PNG. Do not touch the scene thumbnail from this skill.

## Logo (`make_logo.py`)

- Three files in `promote/logo/`: `<slug>_wordmark.png` (transparent, hard offset shadow in `ink`; also used by `compose_social.py` and the page header), `<slug>_lockup_on_black.png` (wordmark, dashed rule, tagline), `<slug>_icon_1024.png` (glowing `icon_text` in `accent` over a dark tile checker, optional `icon_top` / `icon_bottom` labels).
- Fonts: a bold condensed display face. `brand.font` / `brand.font_small` when those files exist, else the first system face found (Impact, Arial Bold, DIN Condensed Bold, Arial Narrow Bold; DejaVu / Liberation on Linux), printed on each run. macOS ships `/System/Library/Fonts/Supplemental/Impact.ttf` (wordmark and glyph) and `DIN Condensed Bold.ttf` (tagline and labels); Windows `C:\Windows\Fonts\impact.ttf` and `arialnb.ttf`. Match the scene's cover font if it has one, and pull `text` / `accent` colours from the scene's palette.
- Long taglines shrink automatically to fit the lockup. A long name just makes a wider wordmark.
- Expanded kit: flat `TEXT` / `INK` / `ACCENT` wordmarks (`wordmark(fill, None)`), and a themed variant built from the game's own iconography (Eeireport added a split-flap departures-board version).

## Composition (`compose_social.py`)

- Key art: wordmark at 58 % width (landscape) or 80 % (square), with a soft dark halo behind it for legibility.
- X header 1500×500: the middle band of the landscape plate, wordmark on `x_header_logo` side.
- Quote cards 1080×1080: render, bottom gradient, small `quote_tag` label in the accent colour, the line in upper-case DIN at 92 px (~28 characters per line), and a small wordmark bottom right. The script warns when a line is too wide. Break it with `\n`.
- Event-page banners (optional, `"event_banners": true` or `--events`): 1340×670 from the landscape key art and 716×1814 from the square one, wordmark at `keyart_logo_y`. Saved as progressive JPEG, stepping quality down from 92 by 4 until each file is ≤ 500,000 bytes. The script warns if it can't get there. The tall banner is a narrow centre strip, so check the subject survives the crop.
- The 1080×1920 key art (expanded kit) posts to Instagram and TikTok Stories, whose own UI covers the top 250 px and the bottom 320 px, and TikTok's buttons the right edge (x ≥ 960, y 700–1500). Keep the lockup clear of them (`keyart_logo_y`), and leave an empty band around y 1010–1430 when the creator plans a native sticker (poll, question, link) on top.
- Read the composed images: the logo must sit off the subject, lines must not overflow, and the tag must not collide with props.
