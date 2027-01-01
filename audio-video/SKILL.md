---
name: audio-video
description: "Sound and video in Decentraland scenes (AudioSource, AudioStream, VideoPlayer): effects, UI clicks, music, ambience, radio, live streams, DCL Cast, video screens. Also for finding audio clips or designing a soundscape. Audio-reactive visuals → audio-analysis."
---

# Audio and Video in Decentraland

## When to Use Which Media Component

| Need | Component | Key difference |
| --- | --- | --- |
| Sound effect or music from a file | `AudioSource` | Local file, spatial by default, one-shot or looping |
| Radio or live audio from a URL | `AudioStream` | External URL, non-spatial by default, continuous, cannot seek |
| Video on a surface (screen, billboard) | `VideoPlayer` + `Material.Texture.Video` | Needs a mesh to display on |

**References** (in `{baseDir}/references/`):

| Read | When |
| --- | --- |
| `audio-catalog.md` | any sound is needed: 50 free Decentraland clips with download URLs |
| `sound-design.md` | the catalog lacks the sound, or you make or rework one: `ffmpeg` and REAPER paths, checking by measurement, loops, delivery |
| `free-audio-sources.md` | downloading a recording from outside the catalog: sources, licences, credits |
| `sound-recipes.md` | layering recordings into a creature, drone, hum or wingbeat |
| `reaper-rpp.md` | generating a REAPER project as text (headless path) |
| `ambience-design.md` | wiring a whole soundscape: sparse opening, silence and stingers, camera-attached loops, biome zones, one-shots synced to animation, creature voices |
| `media-reference.md` | component fields, audio and video event APIs, video materials, video on a GLB, a stretched picture, confirming the preview loop bug |
| `media-patterns.md` | a shared radio; a scheduled show; any seek, `src` switch or cue driven by video time |
| `cast-and-admin-screens.md` | code with `@dcl/sdk/cast`, or an Admin Tools video screen |

## Audio Sourcing

Before referencing any audio file path in code, search `{baseDir}/references/audio-catalog.md` (UI clicks, ambients, music, game mechanics, sound effects).

1. If the catalog has fitting clips, suggest them to the user: name each clip and its use.
2. **Ask** how they want to proceed: download catalog clips, or placeholder paths for their own files.
3. Catalog clips, once the user confirms: `mkdir -p assets/Audio && curl -o assets/Audio/<name>.mp3 "<URL>"`. Do not tell the user you cannot download audio: `curl` works on the catalog URLs.
4. Placeholders: use a clear path (e.g. `assets/Audio/<name>.mp3`) and tell the user which files to drop in where.

**Sounds the catalog lacks, or that must fit this scene** (a creature, a place, machinery, weather, animals): build them from **real free recordings** (Freesound CC0, NPS, Wikimedia Commons, …), trimmed, layered and re-pitched. This is the regular route, not a last resort: creators reject sounds synthesized from tones or noise as "too synthetic", and a real recording trimmed with `ffmpeg` beats them. The ElevenLabs library (AI-generated, uncurated, licence unclear) comes last. Whenever you make or rework sounds, **suggest REAPER** to the user (free, fully functional 60-day evaluation; an MCP server lets you drive it). Start at `{baseDir}/references/sound-design.md`.

**Credit what needs it.** Every file under CC BY, CC BY-SA or terms that ask for credit (Freesound "Attribution", NASA, NOAA, ElevenLabs) gets a TASL line (title, author, source, licence, "modified" if processed) in the scene's sources record (e.g. `design/audio-sources.md`) and a credit players can see: an in-scene credits sign or UI, or a line in `display.description`. CC BY-SA makes the edited sound BY-SA too. Public domain and CC0 need none. Detail: `{baseDir}/references/free-audio-sources.md` → *Attribution*.

**Folder:** default `assets/Audio/`; reuse an existing legacy (`assets/scene/Audio/`) or asset-pack folder if the scene has one rather than creating a parallel `assets/Audio/` (**create-scene** step 3). Reference Creator Hub asset paths (`assets/asset-packs/`, `assets/custom/`) as-is.

## AudioSource (Sound Effects & Music)

Fields: `audioClipUrl: string` (required, a **local file** in the scene: download external clips first), `playing?: boolean`, `loop?: boolean`, `volume?: number` (default 1.0), `pitch?: number` (playback speed, default 1.0), `currentTime?: number` (where playback starts, in seconds, default 0; the client never writes the live position back), `global?: boolean` (default false = spatial; `true` = same volume everywhere).

**Every `AudioSource` entity needs a `Transform`, including `global: true` ones.** Without one the SDK, the build and the headless engine accept the component, but the Unity Explorer never plays it and logs no error. Create `Transform.create(entity)` (any position) before `AudioSource.create`.

**A source placed in the scene** (an ambience bed, a fountain, a speaker) is a composite entity, which code finds by name to start and stop (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*); code creates only sources spawned at runtime.

### Files and formats

Supported: `.mp3` (recommended for music), `.ogg` (recommended for sound effects, smaller), `.wav`.

- **Music and long loops ship as MP3 or OGG, never WAV** (a minute of stereo WAV is about 10 MB, and it counts against scene size and load time): `ffmpeg -i in.wav -b:a 128k out.mp3`. Only tiny one-shots may stay WAV.
- **A short loop that must be seamless (an engine hum, a drone, a machine) ships as OGG.** MP3 encoders pad the start and end with silence and the desktop client does not handle that padding, so it can play as a skip at every loop [UNVERIFIED in-world: whether Unity's MP3 decoder trims it]. Cut the loop where its end matches its start and crossfade the seam: `ffmpeg -i in.wav -c:a libvorbis -q:a 5 out.ogg`.
- The mobile client loops any format by replaying the clip when it ends, which leaves a gap of at least a frame at every loop point; a longer loop makes that gap rarer.

### Playing and repeating a sound

```typescript
AudioSource.playSound(entity, 'assets/Audio/click.mp3') // plays from 0; desktop ignores it while this clip still plays
AudioSource.stopSound(entity)                            // stops, writes currentTime 0
```

- **Use `playSound(entity, clipUrl, resetCursor = true)` and `stopSound(entity, resetCursor = true)`; do not hand-mutate `getMutable().playing` to retrigger.** The helpers always re-send the component. A hand-set `playing = true` (or false then true) is silently dropped when the values are unchanged (LWW-CRDT dedup), so the second and later triggers may do nothing. Changing `volume`, `pitch` or `loop` through `getMutable` is fine and keeps the clip playing.
- `playSound` creates the `AudioSource` if missing and always returns `true`; `volume`/`pitch`/`global`/`loop` set earlier carry over. `stopSound` returns `false` when there is no `AudioSource`.
- `resetCursor: false` leaves `currentTime` at the last value the scene wrote, which is not the live position (*Pausing needs your own clock* below).

**On desktop, the same clip does not restart while it is still playing** (the Bevy web client does restart it).

- Desktop seeks only when the source is stopped or the `currentTime` it receives differs from the last one it applied, and `playSound` sends `0` every time. So `playSound` plays from 0 once the clip has ended, and does nothing while it still plays.
- A `stopSound` and a `playSound` in the same frame merge into one update, which also does nothing while the clip plays. A stop in one frame and a play in a later one usually restarts it, but a busy Explorer can lose the gap: don't build rapid repeats on it.
- A different URL always swaps the clip and plays it.

**One `AudioSource` plays one clip at a time.** Cues that can overlap (a click, a verdict sting, a death sound) each need their own entity, and a sound that can repeat before it ends (rapid clicks, footsteps, hits, coin pickups) needs a small pool of entities:

- Take an idle slot first (`AudioSource.get(e).playing` is `false` once a one-shot ends on its own). When every slot is busy, skip the play or add a slot: a busy slot playing the same clip ignores `playSound`, and one playing another clip gets cut, so a pure round-robin pool silently cuts long clips.
- Keep music, ambience and any loop whose volume you ride on dedicated entities outside the pool, and play a loop that belongs to a thing (an engine, a fire) from that thing's own entity.
- Drop a repeat of a cue within about 0.1 s of the previous one, and skip positional one-shots too far from the player to hear.
- Check each clip's length against the moment it plays in (`ffprobe -v quiet -show_entries format=duration -of csv=p=0 file.mp3`): a 10 s sting over a 2 s gameplay beat is cut off by the next cue or spills past it.

**Vary pitch on repeated one-shots** (footsteps, hits, pickups, clicks) by about ±5–7% per play, or they sound mechanical. `pitch` shifts speed and tone together, so keep the spread small. Skip it for music, voice lines and UI cues whose exact note matters.

```typescript
// entity already has an AudioSource (getMutable throws otherwise)
function playVaried(entity: Entity, clip: string, spread = 0.06) {
  AudioSource.getMutable(entity).pitch = 1 + (Math.random() * 2 - 1) * spread // 0.94–1.06
  AudioSource.playSound(entity, clip) // keeps the pitch just set; plays from 0 if the entity is idle
}
```

Use an idle entity from the pool: on one still playing, the new pitch bends the current clip audibly without restarting it.

### Starting, pausing and finishing

- **Start a track when it is needed.** A loop created at load with `playing: true, volume: 0` plays silently for the whole session. Create it with `playing: false`, start it when its moment comes and stop it when the moment ends. Two exceptions: music layers that must stay in sync (start them together and fade between them), and music ducked mid-track.
- **Players must interact with the scene (click) before audio can play** (browser autoplay policy). To have a file ready at that instant, pre-load it with `AssetLoad`.
- A sound started at scene startup plays **behind the Explorer's loading screen**. Gate intro audio on `EngineInfo.sceneHidden` flipping to `false`: **scene-runtime**. The flag tracks only the loading screen; opening the map or backpack doesn't set it.
- **Pausing needs your own clock.** `stopSound(entity, false)` then `playSound(entity, url, false)` plays from the last `currentTime` the scene wrote, usually 0. To resume where it stopped, add `dt * pitch` to your own position while the track plays (wrap it by the clip length on a loop); then set `AudioSource.getMutable(entity).currentTime` to it and call `playSound(entity, url, false)` in the same frame. A stopped source always seeks to `currentTime`, so it resumes there, give or take a frame.
- **Detecting when a sound finishes:** when a non-looping clip ends on its own, the engine flips `playing` back to `false`. Poll with the READ-ONLY getter and edge-detect `true → false`; `getMutable` would dirty the component every frame:

```typescript
let wasPlaying = false
engine.addSystem(() => {
	const isPlaying = AudioSource.get(entity).playing ?? false
	if (wasPlaying && !isPlaying) console.log('sound finished') // chain next sound/action here
	wasPlaying = isPlaying
})
```

A scene-initiated `stopSound()` is your own write, and looping clips never flip the flag. `audioEventsSystem` (below) gives a callback instead. Treat both as notifications, not guarantees: never hard-block on them without a timeout fallback.

### Volume and distance

- **Write levels in dB through one converter.** `volume` is a linear gain (`0.2` and `0.4` are only 6 dB apart). Keep each level as a named dB constant and convert at the call site: `const db = (dB: number) => Math.pow(10, dB / 20)` (`db(0)` = 1, `db(-6)` ≈ 0.5, `db(-20)` = 0.1). A production scene mixes its ambience beds at about -33 dB by day and -40 dB at night.
- **`volume` tops out at 1 (0 dB)** on desktop and mobile: `volume: 2` or a positive dB level is no louder. Make a quiet clip louder in the file.
- Default optional levels with `??`: `volume || 1` turns a deliberate `0` into full volume, and the same trap hits `loop`, `pitch` and `currentTime`.
- **There is no fade or crossfade API.** Ease `AudioSource.getMutable(entity).volume` toward a target in a system, writing only while the value is changing. To duck music and bring it back mid-track, keep it `playing: true` at volume 0.
- On mobile, volume and spatial attenuation can sound different from desktop: check levels on a phone.

**Spatial falloff is very wide: `global: false` is not "only in this room".** `AudioSource` has no distance fields. Desktop uses a logarithmic curve (`minDistance` 1 m, `maxDistance` 500 m), a gain of about `1 / distance`: about −20 dB at 10 m and −38 dB at 80 m. Two consequences:

- **Quiet room beds bleed into every room** ("the sounds play everywhere"). Gate a room bed in a throttled system on distance from the player: `playing: false` and `volume: 0` beyond a radius, volume ramped up inside it, writing only on change. The radius depends on the room, the clip and its `volume`; tune it in-world. *Fix verified in code only, not re-listened in-world.*
- **One sound that must carry far** (an engine over water) is lost long before 500 m. Make it `global: true` and set `volume` from the camera's distance yourself, e.g. `maxVolume * (1 - d / range) ** 1.5`, writing it only when it moves by about 0.005 and the `pitch` only when it moves by 0.01.

## AudioStream (Streaming)

Stream audio from a URL (radio, live streams; HTTP/HTTPS `.mp3`, `.ogg`, `.aac`). If the user did not supply the URL, confirm the source with them before adding one. Key fields: `url`, `playing`, `volume`.

- Plays at the same volume everywhere by default. Set `spatial: true` with `spatialMinDistance` (default 0) / `spatialMaxDistance` (default 60) for distance-based volume; `VideoPlayer` has the same three fields and defaults. The Unity Explorer makes the stream spatial only when the entity also has a `Transform`; without one the flag is ignored and it plays everywhere.
- `AudioStream.getAudioState(entity)` returns a `PBAudioEvent | undefined` object, not a bare enum: read `AudioStream.getAudioState(entity)?.state`.
- **No playback position:** `AudioStream` and `AudioSource` never report one. To sync visuals to a stream, anchor your own `Date.now()` clock at the play event, or react to live `AudioAnalysis`. A `VideoPlayer` does report its position (`currentOffset` in `videoEventsSystem` events).
- **A shared radio without networking stays in step only per track.** Every client derives the same playlist from the clock, but an `AudioStream` cannot seek, so a late joiner hears the current track from its start and is cut at its scheduled end (a local `AudioSource` can start at `currentTime`, and a `VideoPlayer` at `position`). Recipe: `{baseDir}/references/media-patterns.md` → *Shared radio station*.

## Audio Events System (audioEventsSystem)

Callback on each media state change (not every frame) of an `AudioSource` or `AudioStream` entity:

```typescript
import { audioEventsSystem, MediaState } from '@dcl/sdk/ecs'

audioEventsSystem.registerAudioEventsEntity(entity, (event) => {
  // MS_PLAYING -> MS_READY = the sound stopped; MS_ERROR = the file failed to load
  if (event.state === MediaState.MS_ERROR) console.log('audio failed to load')
})
```

All functions and `MediaState` values: `{baseDir}/references/media-reference.md` → *Audio Events*.

## VideoPlayer

Key fields: `src` (URL or local path), `playing`, `loop`, `volume`, `playbackRate`, `position` (start time in seconds). Non-spatial by default (`spatial: true` as on `AudioStream`).

**Setup:** an entity with `MeshRenderer.setPlane()`, a `VideoPlayer`, and `Material.Texture.Video({ videoPlayerEntity })` applied to its material. Use `Material.setBasicMaterial` (recommended, better performance) or `Material.setPbrMaterial` with emissive for a brighter screen. For a non-primitive shape (curved screens), swap the material of a GLTF model with `GltfNodeModifiers`. Code for each: `{baseDir}/references/media-reference.md`.

- **The picture fills the mesh's UVs whatever the source's shape.** No client letterboxes or crops, and `Material.Texture.Video` has no tiling or offset, so a source whose aspect ratio differs from the screen's is stretched or squashed. Give the screen the source's ratio (`scale` 16 × 9 on a plane for 1920×1080), or make the source match the screen. The Creator Hub Video Screen item is a fixed 16:9 plane (1.6 × 0.9 m at scale 1), and neither it nor Admin Tools fits it to what it plays. When a picture looks stretched or squashed, read `{baseDir}/references/media-reference.md` → *Stretched or squashed picture* before changing anything.
- **Several screens, one video:** share one `VideoPlayer` by using the same `videoPlayerEntity` in each `Material.Texture.Video()`. To switch what a whole venue shows (scheduled show, intermission loop, the Admin Tools screen), point each screen's texture at another player entity and leave the players running; start screens on an unlit black material so they are not grey before any video exists.
- **Monitor playback** with `videoEventsSystem.registerVideoEventsEntity(entity, callback)`, or poll `videoEventsSystem.getVideoState(entity)` (`{baseDir}/references/media-reference.md` → *Video Events*).
- **Restarting a playing video from 0 takes two updates.** Writing `position: 0` again does not seek: the Unity Explorer applies `position` only when `playing` flips, and the Bevy Explorer only when `position` moves ≥ 0.5 s from the last value it was given. Write `playing: false, position: -1`, then in a later tick, ~200 ms on, `playing: true, position: 0`. Two writes in the same tick collapse into one update.
- **Before any other seek, a `src` switch, a schedule or cues timed to a video,** read `{baseDir}/references/media-patterns.md` → *Scheduled video and show control*. A scheduled recording needs no networking: each client computes `position` from the clock.

⚠️ **A scene-local video does not loop in local preview.** With `loop: true` on a file in the scene (a coded player, or a Creator Hub Video Screen on a Local Assets `.mp4`) it plays once, then freezes on the last frame or goes black; the Unity Explorer log shows `partial file` and `av_read_frame: Function not implemented`. The preview server ignores the `Range` requests the player needs to seek back to 0. The file is fine: do not re-encode it. Deployed scenes loop (reported, not re-checked), as does a video in preview from any host that honours ranges, so judge local-file looping in the deployed scene. Bevy not checked. To confirm the cause: `{baseDir}/references/media-reference.md` → *Confirm the preview loop limitation*.

## Live stream and DCL Cast (`@dcl/sdk/cast`)

`import { openCast } from '@dcl/sdk/cast'` (`@dcl/sdk` 7.35.1+) follows the scene's live stream (`livekit-video://current-stream`: an RTMP/OBS stream key, a DCL Cast screen share or a Cast slide presentation) and lets scene code drive it, for an in-world screen or a custom admin panel beside Admin Tools. Roles, commands, state fields, error codes and the polling budget: `{baseDir}/references/cast-and-admin-screens.md`.

- **It never works in local preview** (state `'unavailable'`, `error.code === 'preview'`). Test Cast and stream keys in the deployed scene.
- The mobile app has no DCL Cast support.
- The role passed to `openCast` only decides what the handle sends: the server still checks the wallet, and a refusal arrives as `state.error`.

## Scene open in the Creator Hub

Dragging an audio or `.mp4` file from **Local Assets** onto the viewport spawns a ready sound or Video Screen Smart Item pointed at it (**creator-hub-mcp**).

⚠️ **`VideoPlayer.src` alone is not enough on a Video Screen item.** The admin message bus re-seeds `src` from `asset-packs::VideoScreen.defaultURL` at runtime, so set both, or your `src` is silently replaced by the template's stream URL.

⚠️ **A freshly placed Video Screen plays a demo stream with sound** (`playing: true`, `loop: true`, `volume: 1`). In a scene with its own music, set `asset-packs::VideoScreen.defaultURL` and `VideoPlayer.src` to `""` and `playing: false`, so the screen stays silent until an admin starts something.

⚠️ **Silence in the editor is not a diagnosis.** Babylon plays no scene audio and the Bevy editor opens every scene muted (viewport speaker toggle, *Turn scene sound on*) (**creator-hub-mcp** → Gotchas); verify audio in a real preview before changing `volume` or `playing`.

A screen controlled by Admin Tools (what it plays, Restart, versions): `{baseDir}/references/cast-and-admin-screens.md` → *Admin Tools video screen*.

## Audio-reactive scenes (visualizers, beat sync)

Real-time amplitude and frequency bands from any `AudioSource`, `AudioStream` or `VideoPlayer`: **audio-analysis**.

## Permission for External Media

External audio/video URLs need no scene.json permission: `{baseDir}/../create-scene/references/scene-json.md` → Required Permissions.

## Video Limits & Tips

- **Simultaneous videos**: play more than one at once only if explicitly requested. The maximum depends on each player's quality setting: Low 1, Medium 5, High 10. Treat 1 as the only safe floor.
- **HTTPS required**: video URLs must be HTTPS; HTTP won't work.
- **Supported formats**: `.mp4` (H.264, most compatible), `.webm`, `.ogg`, HLS (`.m3u8`). For live streaming use HLS, the most reliable across clients.
- **Distance-based control**: start the video muted as the player approaches, so the picture is already running and seeked on arrival; unmute inside; when the player is far, `VideoPlayer.deleteFrom` the entity (the Unity Explorer then disposes the media player; a paused player stays alive).
- **Mobile has its own video focus view** (reported by a production team, not checked in client source): tapping a playing screen in the mobile app opens a full-screen view with chat and takes the pointer there. Keep a scene-built "click the screen to focus" camera desktop-only, and branch only after the platform is known (**advanced-input** → *Platform detection*: `isMobile()` is `false` until the explorer answers).
- **Keep keyed media URLs out of scene code.** A URL with a signature or key in its query string ships to every visitor in the scene bundle and expires on its own schedule. Load it from data the scene fetches and keep only a token-free fallback in code, so rotating it needs no redeploy.

## Example scenes

- [audio-source-retrigger-test](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/89,-10-audio-source-retrigger-test): `playSound`/`stopSound`, same-URL retrigger, URL swap, `resetCursor`.
- [audio-visualization](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-10-audio-visualization): `AudioAnalysis` music visualizer.
- [audio-finish](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/89,-11-audio-finish): natural finish told apart from a scene-initiated stop.
- [asset-load](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-12-asset-load): `AssetLoad` pre-loading an mp3, texture, video and glb, with `assetLoadLoadingStateSystem` callbacks (a missing path resolves to `NOT_FOUND`).
- [gltfnodemodifier](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/74,-8-gltfnodemodifier): an HLS stream on specific nodes of a GLB.
- [video-streaming](https://github.com/decentraland/sdk7-goerli-plaza/tree/main/video-streaming): a streamed video on a scene surface.
