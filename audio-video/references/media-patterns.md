# Audio & Video Patterns

## AudioSource

### Basic Setup
```typescript
import { engine, Transform, AudioSource } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const speaker = engine.addEntity()
Transform.create(speaker, { position: Vector3.create(8, 1, 8) })

AudioSource.create(speaker, {
  audioClipUrl: 'assets/Audio/music.mp3',
  playing: true,
  loop: true,
  volume: 0.5,
  pitch: 1.0,
})
```

### Play/Stop/Toggle
```typescript
// Prefer the helpers: they always send the update and write currentTime 0 by default.
// The same clip restarts only once it has ended or was stopped (SKILL.md).
AudioSource.playSound(speaker, 'assets/Audio/music.mp3') // play from 0
AudioSource.stopSound(speaker)                            // stop, reset to 0

// Toggle
let playing = false
playing = !playing
if (playing) AudioSource.playSound(speaker, 'assets/Audio/music.mp3')
else AudioSource.stopSound(speaker)
```

Simple one-time volume/property tweaks on an already-playing clip are fine via `getMutable` (changing volume/loop/pitch keeps it playing). It's specifically *retriggering* `playing` that should go through `playSound`.

### Play on Click
```typescript
import { pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'

const button = engine.addEntity()
// ... set up transform and mesh ...

const audioEntity = engine.addEntity()
Transform.create(audioEntity, { position: Vector3.create(8, 1, 8) })
AudioSource.create(audioEntity, {
  audioClipUrl: 'assets/Audio/click.mp3',
  playing: false,
  loop: false,
  volume: 0.8,
})

pointerEventsSystem.onPointerDown(
  {
    entity: button,
    opts: { button: InputAction.IA_POINTER, hoverText: 'Play sound' },
  },
  () => {
    // playSound plays from 0 once the last click's sound has ended; a click during it is ignored.
    // Clicks faster than the clip: a pool of entities (SKILL.md → One AudioSource plays one clip at a time).
    // Do NOT hand-mutate getMutable().playing for retriggers — LWW-CRDT may dedup repeat clicks.
    AudioSource.playSound(audioEntity, 'assets/Audio/click.mp3')
  }
)
```

### File Organization
```
project/
├── assets/
│   └── scene/
│       └── Audio/
│           ├── click.mp3
│           ├── background-music.mp3
│           └── explosion.ogg
├── src/
│   └── index.ts
└── scene.json
```

---

## AudioStream

### Basic Setup
```typescript
import { engine, Transform, AudioStream } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const radio = engine.addEntity()
Transform.create(radio, { position: Vector3.create(8, 1, 8) })

AudioStream.create(radio, {
  url: 'https://example.com/stream.mp3',
  playing: true,
  volume: 0.3,
})
```

### State Monitoring
```typescript
import { AudioStream, MediaState } from '@dcl/sdk/ecs'

// getAudioState returns PBAudioEvent | undefined ({ state, timestamp }), not a bare enum
const state = AudioStream.getAudioState(radio)?.state
if (state === MediaState.MS_PLAYING) {
  console.log('Stream is playing')
} else if (state === MediaState.MS_ERROR) {
  console.log('Stream error occurred')
}

// Monitor state changes in a system
let lastState: MediaState | undefined = undefined
engine.addSystem(() => {
  const current = AudioStream.getAudioState(radio)?.state
  if (lastState !== current) {
    console.log('Stream state changed:', current)
    lastState = current
  }
})
```

### Shared radio station

Every client builds the same playlist from the clock, so all players hear the same track with no sync message. Only the track is shared: `AudioStream` cannot seek, so a late joiner hears the current track from its start and is cut at its scheduled end.

```typescript
type Track = { url: string; durationSec: number }

function seededRng(seed: number) {
  let s = seed
  return () => { s = (s * 9301 + 49297) % 233280; return s / 233280 }
}

// Same inputs on every client -> same timeline.
function currentTrack(tracks: Track[]): { track: Track; endsAtSec: number } {
  const now = Date.now() / 1000
  const day = Math.floor(now / 86400)
  const rng = seededRng(day)
  const order = [...tracks] // Fisher-Yates with the seeded RNG: same order on every client
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1))
    ;[order[i], order[j]] = [order[j], order[i]]
  }
  let t = day * 86400 // UTC midnight; every durationSec must be > 0
  for (let i = 0; ; i = (i + 1) % order.length) {
    if (now < t + order[i].durationSec) return { track: order[i], endsAtSec: t + order[i].durationSec }
    t += order[i].durationSec
  }
}
```

Switch `AudioStream.url` to the returned track and schedule the next lookup at `endsAtSec` (`timers.setTimeout`, cleared when the player leaves). Start and stop the stream from a `TriggerArea` around the radio rather than leaving it playing scene-wide, create it at `volume: 0` and raise the volume in a self-removing system for a fade-in. For distance falloff use `spatial: true` (`SKILL.md` → *AudioStream*).

---

## VideoPlayer

### Basic Setup
```typescript
import { engine, Transform, VideoPlayer, Material, MeshRenderer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const screen = engine.addEntity()
Transform.create(screen, {
  position: Vector3.create(8, 3, 15.9),
  scale: Vector3.create(8, 4.5, 1), // 16:9 ratio
})
MeshRenderer.setPlane(screen)

VideoPlayer.create(screen, {
  src: 'https://example.com/video.mp4',
  playing: true,
  loop: true,
  volume: 0.5,
  playbackRate: 1.0,
  position: 0,
})

const videoTexture = Material.Texture.Video({ videoPlayerEntity: screen })

// Basic material (recommended — better performance)
Material.setBasicMaterial(screen, { texture: videoTexture })
```

### Video Controls
```typescript
VideoPlayer.getMutable(screen).playing = true    // Play
VideoPlayer.getMutable(screen).playing = false   // Pause
VideoPlayer.getMutable(screen).volume = 0.8      // Change volume
VideoPlayer.getMutable(screen).src = 'https://example.com/other.mp4'  // Change source (with a seek: two steps, see Scheduled video)
```

### Enhanced Video Material (PBR)

For a brighter, emissive video screen:

```typescript
import { Color3 } from '@dcl/sdk/math'

const videoTexture = Material.Texture.Video({ videoPlayerEntity: screen })
Material.setPbrMaterial(screen, {
  texture: videoTexture,
  roughness: 1.0,
  specularIntensity: 0,
  metallic: 0,
  emissiveTexture: videoTexture,
  emissiveIntensity: 0.6,
  emissiveColor: Color3.White(),
})
```

### Video Events
```typescript
import { videoEventsSystem, VideoState } from '@dcl/sdk/ecs'

videoEventsSystem.registerVideoEventsEntity(screen, (videoEvent) => {
  switch (videoEvent.state) {
    case VideoState.VS_PLAYING:
      console.log('Video started playing')
      break
    case VideoState.VS_PAUSED:
      console.log('Video paused')
      break
    case VideoState.VS_READY:
      console.log('Video ready to play')
      break
    case VideoState.VS_ERROR:
      console.log('Video error occurred')
      break
  }
})
```

### Video State Polling
```typescript
engine.addSystem(() => {
  const state = videoEventsSystem.getVideoState(videoEntity)
  if (state) {
    console.log('Video state:', state.state)
    console.log('Current time:', state.currentOffset)
  }
})
```

### Multiple Video Surfaces

Share one VideoPlayer across multiple screens:

```typescript
Material.setPbrMaterial(screen1, {
  texture: Material.Texture.Video({ videoPlayerEntity: videoEntity }),
})
Material.setPbrMaterial(screen2, {
  texture: Material.Texture.Video({ videoPlayerEntity: videoEntity }),
})
```

### Scheduled video and show control

A venue that plays a schedule (recordings at fixed times, live streams, an intermission loop) with no server. Rules behind each step: `SKILL.md` → *Seeking, switching and clock sync*.

```typescript
import { engine, Entity, VideoPlayer, videoEventsSystem, VideoState, timers } from '@dcl/sdk/ecs'

type Show = { src: string; startEpoch: number; lengthSec?: number; loop: boolean; live: boolean }

let target = 0         // seconds the video should be at
let settled = false    // true once currentOffset can be trusted
let settleFrames = 0

export function startShow(player: Entity, show: Show) {
  target = show.live ? 0 : Date.now() / 1000 - show.startEpoch
  if (!show.live && show.loop && show.lengthSec) target %= show.lengthSec
  settled = show.live // a live stream's offset never matches a target
  settleFrames = 0
  VideoPlayer.getMutable(player).playing = false             // step 1: stop
  timers.setTimeout(() => {                                   // step 2: a later tick, one write
    const v = VideoPlayer.getMutable(player)
    v.src = show.src
    v.loop = show.loop
    v.position = show.live ? undefined : target
    v.playing = true
  }, 100)
}

// Per frame: wait for the seek to land, then clear `position` and feed the cue track.
export function showSystem(player: Entity) {
  return () => {
    const s = videoEventsSystem.getVideoState(player)
    if (!s || s.state !== VideoState.VS_PLAYING) return
    if (!settled) {
      settleFrames++
      if (Math.abs(s.currentOffset - target) > 2 && settleFrames < 300) return
      settled = true
      VideoPlayer.getMutable(player).position = undefined // a later pause/resume must not jump back
    }
    runCues(s.currentOffset * 1000) // your cue runner, in ms of video time
  }
}
```

Cue track details:

- Store cues as `{ startMs, endMs, commands }` (an SRT-style text file parses into this cleanly) and fire each once, tracked in a `Set` of indexes. A backwards jump in time (the video looped) clears the set.
- **Late joiners:** on the first update, walk the cues that already ended and run only the commands that set lasting state (lights on, a colour, a BPM). One-shot effects whose time has passed are marked fired and skipped.
- Register command handlers by name, so a new effect is one handler and the cue file stays data.
- Countdown boards: recompute `eventTime - Date.now() / 1000` and rewrite the text once a second. Subtracting `dt` drifts and stops while the client is in the background.
- Refreshing the schedule: compare the current show's row (`JSON.stringify` of old vs new) and restart only when that row changed, so a periodic config poll does not restart the video for everyone.
- Unity sends a `VideoEvent` whenever the playback time changes (`VideoEventsSystem`), so `getVideoState(e).currentOffset` advances frame by frame while playing; register a callback with `registerVideoEventsEntity` only for state changes.

### Video on glTF Model

Use `GltfNodeModifiers` to swap the material of a GLTF model for a video texture:

```typescript
VideoPlayer.create(myEntity, {
  src: 'https://player.vimeo.com/external/552481870.m3u8?s=c312c8533f97e808fccc92b0510b085c8122a875',
  playing: true,
})

GltfNodeModifiers.create(myEntity, {
  modifiers: [
    {
      path: '',
      material: {
        material: {
          $case: 'pbr',
          pbr: {
            texture: Material.Texture.Video({
              videoPlayerEntity: myEntity,
            }),
          },
        },
      },
    },
  ],
})
```

---

## Spatial Audio

### Global (Non-Spatial) AudioSource
```typescript
AudioSource.create(sourceEntity, {
  audioClipUrl: 'assets/Audio/music.mp3',
  playing: true,
  global: true,
})
```

### Spatial VideoPlayer and AudioStream

VideoPlayer and AudioStream are global by default. Make them spatial with min/max distances:

```typescript
VideoPlayer.create(videoPlayerEntity, {
  src: 'https://example.com/video.mp4',
  playing: true,
  spatial: true,
  spatialMinDistance: 5,
  spatialMaxDistance: 10,
})

AudioStream.create(audioStreamEntity, {
  url: 'https://radioislanegra.org/listen/up/stream',
  playing: true,
  volume: 1.0,
  spatial: true,
  spatialMinDistance: 5,
  spatialMaxDistance: 10,
})
```

---

## Free Audio Files Usage

```bash
# Download from catalog
mkdir -p assets/Audio
curl -o assets/Audio/ambient_1.mp3 "https://builder-items.decentraland.org/contents/bafybeic4faewxkdqx67dloyw57ikgaeibc2e2dbx34hwjubl3gfvs2r4su"
```

```typescript
// Reference in code — must be a local file path
AudioSource.create(entity, {
  audioClipUrl: 'assets/Audio/ambient_1.mp3',
  playing: true,
  loop: true,
})
```

---

## Audio Playback Events

```typescript
import { AudioEvent } from '@dcl/sdk/ecs'

engine.addSystem(() => {
  const event = AudioEvent.getOrNull(audioEntity)
  if (event) {
    console.log('Audio state:', event.state)
  }
})
```
