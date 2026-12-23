# Thumbnail: check, capture and crop

The spec (16:9, central square, under 1 MB, casing) is in SKILL.md → *Thumbnail image*. The square crop cuts ≈ 0.219 of the width off each side (x 420–1500 at 1920 wide, x 280–1000 at 1280 wide).

Best practice: a gameplay screenshot with a clear, distinctive logo overlaid and minimal text, still readable at phone-card size.

## Check before pointing `navmapThumbnail` at an image

Whether you captured, rendered or composed it:

1. Byte size and dimensions: `ls -l <path>`, then `sips -g pixelWidth -g pixelHeight <path>` (macOS) or `magick identify -format "%wx%h\n" <path>`.
2. Crop the central square and look at that, not at the full frame (a title running edge to edge looks fine in the full frame):

   ```bash
   OUT="${TMPDIR:-/tmp}/thumb-square.png"
   # macOS
   H=$(sips -g pixelHeight <path> | awk '/pixelHeight/{print $2}'); sips -c $H $H <path> --out "$OUT"
   # ImageMagick (any OS)
   H=$(magick identify -format %h <path>); magick <path> -gravity center -crop ${H}x${H}+0+0 +repage "$OUT"
   ```

3. Read the square image. **Done when** every word of the text and the main subject are inside it, the ratio is 16:9 and the file is under 1 MB. Otherwise recapture or re-render.

Over 1 MB: export JPEG at high quality. `ffmpeg -i cover.png -q:v 2 cover.jpg` gives around 100 KB at 1344x756. Keep a PNG only if it stays under the cap.

## Capture it with the unity-explorer MCP

Run the scene in preview (**unity-explorer-mcp**), move the camera to frame a shot that shows what the scene is about, with the essential content in the middle third, and capture a UI-less PNG:

```bash
# <skill-dir> is the unity-explorer-mcp skill's base directory
<skill-dir>/scripts/screenshot.sh --world-only --png -w 1920 -o assets/Images/thumbnail.png
```

For a native 16:9 frame, launch the client directly with `--windowed-mode --resolution 1920x1080` (**unity-explorer-mcp** → `reference/setup.md`); the Explorer drops both flags when they go through `npm run start`. Otherwise normalize it:

```bash
# ImageMagick: center-crop to 16:9 and resize, in one step
magick assets/Images/thumbnail.png -resize 1920x1080^ -gravity center -extent 1920x1080 assets/Images/thumbnail.png

# macOS, no extra tooling: -c takes HEIGHT then WIDTH, both centered
sips -g pixelWidth -g pixelHeight assets/Images/thumbnail.png   # read the source size first
sips -c 1080 1920 assets/Images/thumbnail.png --out assets/Images/thumbnail.png   # center-crop a larger frame
sips -z 1080 1920 assets/Images/thumbnail.png                              # then resample to exactly 1920x1080
```

Point `display.navmapThumbnail` at the resulting path.
