# Media Components Reference

## AudioSource — Full Fields

```typescript
import { AudioSource } from '@dcl/sdk/ecs'

AudioSource.create(entity, {
  audioClipUrl: 'assets/Audio/effect.mp3',  // Path to local audio file (required)
  playing: false,                      // Start/stop playback
  loop: false,                         // Loop when finished
  volume: 1.0,                         // Volume 0.0 to 1.0 (default 1.0)
  pitch: 1.0,                          // Playback speed (0.5 = half, 2.0 = double, default 1.0)
  currentTime: 0,                      // Where playback starts, in seconds (default 0); never updated with the live position
  global: false                        // true = non-spatial, same volume everywhere (default false = spatial)
})
```

**Supported formats:** `.mp3` (recommended), `.ogg`, `.wav`

Audio is spatial by default — volume decreases with distance from the entity. Place the entity where the sound should originate.

### Playback Control

```typescript
const audio = AudioSource.getMutable(entity)
audio.playing = true   // Play
audio.playing = false  // Stop
audio.volume = 0.5     // Adjust volume
audio.pitch = 1.5      // Speed up
```

### Retrigger / Replay (use the helpers)

Use `playSound` / `stopSound` to play and stop. They write the whole component, so an update with identical parameters is still sent — hand-mutating `getMutable().playing` can be silently deduped by the LWW-CRDT when values are unchanged, so repeat clicks may do nothing. The Explorer ignores a repeat of the same clip while it is still playing (SKILL.md → *The same clip does not restart while it is still playing*); repeats that overlap need a pool of entities.

```typescript
// Signatures:
//   AudioSource.playSound(entity, src: string, resetCursor = true): boolean  // creates the AudioSource if missing; always true
//   AudioSource.stopSound(entity, resetCursor = true): boolean               // false if the entity has no AudioSource

AudioSource.playSound(entity, 'assets/Audio/effect.mp3')        // play from 0 (desktop ignores it while this clip still plays)
AudioSource.playSound(entity, 'assets/Audio/effect.mp3', false) // play from the currentTime last written (not the live position)
AudioSource.stopSound(entity)                             // stop, write currentTime 0
AudioSource.stopSound(entity, false)                      // stop, leave currentTime as last written
```

`playSound` sets `audioClipUrl = src`, `playing = true`, and (when `resetCursor`) `currentTime = 0`. Equivalent low-level pattern if you need full control: `AudioSource.createOrReplace(entity, { audioClipUrl, playing: true })` — always emits a CRDT PUT.

**Retrigger semantics** (unity-explorer `UpdateAudioSourceSystem.HandleSDKChanges`): with the same clip still playing, `playing: true` seeks only when `currentTime` differs from the last value the Explorer applied, so resending `0` does nothing. A stopped source (stopped by the scene, or ended on its own) always seeks to `currentTime` (or 0) and plays. Changing `audioClipUrl` while playing stops the current clip and plays the new one once it loads. Pausing and resuming: SKILL.md → *Pausing needs your own clock*.

Do NOT do this for retriggers — it works on the first click but may be swallowed afterward:
```typescript
const audio = AudioSource.getMutable(entity)
audio.playing = true
audio.currentTime = 0   // if playing/currentTime already had these values, LWW may dedup the PUT
```

### Audio Events (playback state changes, incl. finish detection)

Mirrors `videoEventsSystem`, but for `AudioSource` and `AudioStream` entities. The event's `state` is a `MediaState` enum value (`MS_NONE`, `MS_ERROR`, `MS_LOADING`, `MS_READY`, `MS_PLAYING`, `MS_BUFFERING`, `MS_SEEKING`, `MS_PAUSED`).

```typescript
import { audioEventsSystem, MediaState } from '@dcl/sdk/ecs'

audioEventsSystem.registerAudioEventsEntity(entity, (event) => {
  // MS_PLAYING -> MS_READY = the sound stopped (natural finish for AudioSource clips)
  // MS_ERROR = the file failed to load
  console.log('audio state:', event.state, 'at', event.timestamp)
})

const latest = audioEventsSystem.getAudioState(entity)  // last reported PBAudioEvent | undefined
audioEventsSystem.hasAudioEventsEntity(entity)          // is a callback registered
audioEventsSystem.removeAudioEventsEntity(entity)       // unregister
```

For AudioSource clips the engine also flips the component's `playing` field back to `false` on natural finish — pollable with the read-only `AudioSource.get(entity).playing` (see SKILL.md).

## AudioStream — Full Fields

```typescript
import { AudioStream } from '@dcl/sdk/ecs'

AudioStream.create(entity, {
  url: 'https://stream.example.com/radio.mp3',  // Streaming URL (required)
  playing: true,                                   // Start/stop stream
  volume: 0.5,                                     // Volume 0.0 to 1.0
  spatial: false,                                  // default false: same volume everywhere
  spatialMinDistance: 0,                           // default 0
  spatialMaxDistance: 60                           // default 60
})
```

**Supported stream formats:** HTTP/HTTPS audio streams (`.mp3`, `.ogg`, `.aac`)

AudioStream is global by default: it plays at the same volume regardless of player distance, which suits background music. With `spatial: true` it fades with distance between the two spatial distances (`PBAudioStream` fields 4–6); the Unity Explorer applies `spatial` only when the entity also has a `Transform`. It has no playback position and cannot seek.

## VideoPlayer — Full Fields

```typescript
import { VideoPlayer } from '@dcl/sdk/ecs'

VideoPlayer.create(entity, {
  src: 'assets/Videos/clip.mp4',    // Local file or external URL (required)
  playing: true,              // Start/stop playback
  loop: false,                // Loop when finished
  volume: 1.0,                // Volume 0.0 to 1.0
  playbackRate: 1.0,          // Playback speed
  position: 0                 // Start time in seconds
})
```

**Supported formats:**
- `.mp4` (H.264) — most compatible
- `.webm` — good quality, smaller files
- `.ogg` — open format
- `.m3u8` (HLS) — live streaming, most reliable for streams

### Video Texture Setup

VideoPlayer alone doesn't display video. You must create a video texture and apply it to a mesh:

```typescript
// 1. Create mesh surface
MeshRenderer.setPlane(entity)

// 2. Create video texture referencing the VideoPlayer entity
const videoTexture = Material.Texture.Video({ videoPlayerEntity: entity })

// 3. Apply as basic material (best performance)
Material.setBasicMaterial(entity, { texture: videoTexture })

// OR as PBR material with emissive (self-lit screen)
Material.setPbrMaterial(entity, {
  texture: videoTexture,
  roughness: 1.0,
  specularIntensity: 0,
  metallic: 0,
  emissiveTexture: videoTexture,
  emissiveIntensity: 0.6,
  emissiveColor: Color3.White()
})
```

### Live Streaming

```typescript
// HLS stream
VideoPlayer.create(entity, {
  src: 'https://example.com/stream.m3u8',
  playing: true
})

// LiveKit video stream: the scene's stream key, DCL Cast or a Cast presentation
VideoPlayer.create(entity, {
  src: 'livekit-video://current-stream',
  playing: true
})
```

To know whether that stream is live, from what source, and to drive DCL Cast from code, use `@dcl/sdk/cast` (next section).

### Live stream and DCL Cast (`@dcl/sdk/cast`)

`@dcl/sdk` 7.35.1+. Source: dcl-one `library/js-sdk-toolchain/packages/@dcl/sdk/src/cast/` (`README.md`, `machine.ts`, `runtime.ts`).

Exports: `openCast`, `contain`, `ratio`, and the types `Cast`, `CastError`, `Code`, `Command`, `Following`, `Key`, `Kind`, `Playback`, `Retry`, `Role`, `Show`, `Size`, `Slides`, `State`, `Stream`, `StreamKey`, `Video`.

```typescript
import { openCast } from '@dcl/sdk/cast'

// screen: an entity with Transform (scale = the max size), a plane mesh and Material.Texture.Video({ videoPlayerEntity: screen })
const cast = openCast('admin')
cast.show(screen) // VideoPlayer.src = 'livekit-video://current-stream', scale fitted to the picture
cast.onChange((state) => {
  if (state.tag !== 'following') return
  if (state.stream.tag === 'live') console.log('live from', state.stream.source.kind)
  if (state.show.tag === 'showing') console.log(`slide ${state.show.slides.slide + 1}/${state.show.slides.count}`)
  if (state.error) console.log(state.error.of, state.error.code)
})
cast.send({ do: 'slide', to: 'next' })
```

**Roles and commands** (`Command<R>`; a command above the role fails with `error.code: 'forbidden'`, and the TypeScript type withholds `send` from a viewer):

| Role | Reads | `send(cmd)` |
| --- | --- | --- |
| `'viewer'` | room tracks, slide state (no server request) | none |
| `'admin'` | + presenters, while a stream is live | `{ do: 'promote' \| 'demote', who: string }`, `{ do: 'slide', to: 'next' \| 'prev' \| number }`, `{ do: 'play', video: number }`, `{ do: 'pause' }`, `{ do: 'stop' }` |
| `'owner'` | + stream key | + `{ do: 'generate' \| 'reset' \| 'revoke' \| 'link' }`, `{ do: 'present', file: string }` |

- `slide` / `play` / `pause` / `stop` are published to the presentation bot; they do nothing while `show.tag` is `'none'`.
- Server writes go one at a time: another write while one is pending fails with `code: 'busy'` and `retry: { tag: 'at', ms }`. `present` needs a held stream key (`code: 'noKey'` otherwise).
- The module never promotes a wallet on its own; an admin joins as presenter with `{ do: 'promote', who: state.me }`.

**State** (`State`):
- `{ tag: 'connecting', role, at, tries }` → realm read pending, retried with backoff.
- `{ tag: 'unavailable', error }` → `error.code === 'preview'` in local preview; final.
- `Following`: `role`, `me` (lowercased address), `stream: { tag: 'off' } | { tag: 'live', source: { identity, kind, size? } }` with `kind: 'presentation' | 'screen' | 'cast' | 'rtmp' | 'other'`; `video: 'loading' | 'playing' | 'stalled' | 'paused' | 'error'` (from the first shown screen's `videoEventsSystem` state); `key` (`'hidden'` for non-owners; owner: `'unknown' | 'none' | 'expired' | 'revoked'`, or `'active' | 'expiring' | 'replaced'` with `key: { key, endsAt, url?, links?: { stream, watch } }`; `'expiring'` = under 24 h left, `'replaced'` = another admin made a new key); `presenters: string[]`; `show: { tag: 'none' | 'detected' } | { tag: 'showing', slides: { id, file, slide, count, videos, video, size? } }` (`slides.video: 'idle' | 'loading' | 'playing' | 'paused' | 'error'`); `error?: CastError`.
- `{ tag: 'closed' }` after `close()`.

**`CastError`**: `{ code, of, status, message, retry }`, `code: 'preview' | 'forbidden' | 'pending' | 'live' | 'busy' | 'noKey' | 'timeout' | 'rejected' | 'unavailable' | 'invalid'`, `retry: { tag: 'never' } | { tag: 'at', ms }`. A failed read retries no sooner than its period, then with backoff up to 5 min.

**Budget per handle**: tracks once a second and slide packets four times a second (both local to the explorer), each server read (stream key, presenters) at most once a minute, one write at a time. Several handles share one subscription to the `presentation` comms topic.

**Screen shape**: `ratio(state)` is the slide size while a presentation shows, else the stream's size where the explorer reports it (Unity does, the web Explorer does not), else `0`. `contain([w, h], ratio)` returns the largest `[w, h]` of that ratio inside the box. `show(screen, false)` leaves the scale alone; calling it on a fitted screen restores its original size.

### Video Events

```typescript
import { videoEventsSystem, VideoState } from '@dcl/sdk/ecs'

videoEventsSystem.registerVideoEventsEntity(entity, (event) => {
  console.log('State:', event.state)          // VideoState enum
  console.log('Time:', event.currentOffset)   // Current playback time
  console.log('Length:', event.videoLength)    // Total duration
})

// Poll current state
const state = videoEventsSystem.getVideoState(entity)
```

**VideoState values:** `VS_READY`, `VS_PLAYING`, `VS_PAUSED`, `VS_ERROR`, `VS_BUFFERING`, `VS_SEEKING`, `VS_LOADING`, `VS_NONE`

### Multiple Screens, One Video

```typescript
// One VideoPlayer, shared across screens
VideoPlayer.create(screen1, { src: 'assets/Videos/shared.mp4', playing: true })
const tex = Material.Texture.Video({ videoPlayerEntity: screen1 })
Material.setBasicMaterial(screen1, { texture: tex })
Material.setBasicMaterial(screen2, { texture: tex })
```

### Video Limits

| Quality Setting | Max Simultaneous Videos |
|----------------|------------------------|
| Low | 1 |
| Medium | 5 |
| High | 10 |

## AudioAnalysis (Advanced)

Real-time amplitude + 8-band frequency data from any `AudioSource`, `AudioStream`, or `VideoPlayer`. Used for music visualizers, reactive environments, and beat-synced animations. Desktop: all three sources. Mobile: `AudioSource` only (`AudioStream`/`VideoPlayer` read 0; band values differ by a constant factor).

```typescript
import { AudioAnalysis, AudioAnalysisView } from '@dcl/sdk/ecs'

// Enable on an entity that already has AudioSource / AudioStream / VideoPlayer
AudioAnalysis.createAudioAnalysis(audioEntity)

// Pre-allocate the view ONCE; reuse every frame
const view: AudioAnalysisView = { amplitude: 0, bands: new Array<number>(8) }

engine.addSystem(() => {
  AudioAnalysis.readIntoView(audioEntity, view)
  // view.amplitude (number) and view.bands[0..7] are now populated
})
```

For full coverage (modes, gains, gotchas, and a complete visualizer example) see the dedicated `audio-analysis` skill.
