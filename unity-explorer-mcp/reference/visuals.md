# Visuals & captures reference

## Captures

- **A `screenshot` shows the current state; never re-shoot "after a beat".** It waits out a camera blend (up to 1.5 s; the caption says so, or that it was still blending; `waitForCameraBlend: false` opts out), and `reload_scene` returns only after the reloaded scene has ticked and rendered.
- **Sub-second events are `capture_sequence`, never repeated screenshots.** `count` frames `intervalSec` apart (0.05 s to 2 s) are captured at the true interval and written under the app's temporary cache; the result lists each frame's path and timestamp and how many ran `late`, with no image inline: read only the frames you need. `(count - 1) * intervalSec` stays within 20 s, so at 2 s a call returns at most 11 frames and a slow burst needs several calls.
- **One capture at a time.** Two `screenshot`s in one tool batch collide and the second fails with "A capture is already in progress (screenshot); retry when it completes": re-issue it alone. A `screenshot` batched *after* a `capture_sequence` waits for it.
- `scripts/screenshot.sh -n N -i SEC` is `capture_sequence` from the shell (chunked to the tool's per-call maximum: 20 frames, or fewer when the interval would push the burst past 20 s), copying the frames to `$TMPDIR/mcp-shots`; `-h` prints the flags.

## Visual tuning

- `screenshot`'s `worldOnly` (the script's `--world-only`) renders with full post-processing, bloom included. Halo spread reads slightly tighter than in the full view, so do final glow tuning on full-view frames.
- Neon emissive recipe (with bloom, against a sunset skybox):
  - Pin one emissive channel to exactly 0 (e.g. `(1, 0, 0.6)` magenta): a small minor channel (0.15-0.2) times `emissiveIntensity` 6+ whites the whole surface out.
  - Green-heavy hues (cyan) bloom to white far faster than magenta and desaturate against the pink haze, so dim or blue-shift them (`(0, 0.35, 0.8)` works); magenta stays saturated at intensity 6-15.
  - A large on-screen emitter always whites out at its core and carries its hue in the halo: judge hue from gameplay distance.
  - Bloom already provides the halo: an alpha-blended "glow shell" box around the emitter reads as a grey display case.
- UiBackground texture entities render far stronger than a near-zero `color` alpha suggests (a 0.05-alpha noise overlay fully obscures the image beneath). For flicker/glitch overlays, mount/unmount the entity conditionally (`{cond ? <UiEntity .../> : null}`) instead of animating alpha near zero.
- Thin geometry (a door panel ~0.1m) is invisible edge-on: a panel "open" at ~90-110° reads as a sliver from the front. Check the pose via ECS rotation (`get_entity_details` quaternion) as well as pixels, and prefer open angles like ~135° when front visibility matters.
- `SkyboxTime.create(engine.RootEntity, { fixedTime })` pins the scene to a permanent time of day regardless of launch flags.
