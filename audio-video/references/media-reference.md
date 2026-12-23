# Media Components Reference

Rules for using each component: `SKILL.md`. This file holds fields, event APIs and video materials.

## AudioSource: Full Fields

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

Play and stop with `playSound` / `stopSound` (`SKILL.md` → *Playing and repeating a sound*). The low-level equivalent, `AudioSource.createOrReplace(entity, { audioClipUrl, playing: true })`, is also always sent.

### Audio Events

For `AudioSource` and `AudioStream` entities; import `audioEventsSystem` and `MediaState` from `@dcl/sdk/ecs`.

- `registerAudioEventsEntity(entity, callback)`: the callback receives a `PBAudioEvent` (`state: MediaState`, `timestamp: number`) only when the state changes.
- `removeAudioEventsEntity(entity)`: unregisters. The entity is also unregistered when it is removed or loses its `AudioSource`/`AudioStream`.
- `hasAudioEventsEntity(entity)`: `boolean`.
- `getAudioState(entity)`: latest `PBAudioEvent | undefined`. `AudioStream.getAudioState` is the same read for streams only.

**MediaState values:** `MS_NONE`, `MS_ERROR` (the file failed to load), `MS_LOADING`, `MS_READY`, `MS_PLAYING`, `MS_BUFFERING`, `MS_SEEKING`, `MS_PAUSED`. `MS_PLAYING` → `MS_READY` = the sound stopped (natural finish for `AudioSource` clips).

## AudioStream: Full Fields

```typescript
import { AudioStream } from '@dcl/sdk/ecs'

AudioStream.create(entity, {
  url: 'https://stream.example.com/radio.mp3',  // Streaming URL (required)
  playing: true,                                   // Start/stop stream
  volume: 0.5,                                     // Volume 0.0 to 1.0
  spatial: false,                                  // default false: same volume everywhere; true needs a Transform
  spatialMinDistance: 0,                           // default 0
  spatialMaxDistance: 60                           // default 60
})
```

## VideoPlayer: Full Fields

```typescript
import { VideoPlayer } from '@dcl/sdk/ecs'

VideoPlayer.create(entity, {
  src: 'assets/Videos/clip.mp4',    // Local file or external HTTPS URL (required)
  playing: true,              // Start/stop playback
  loop: false,                // Loop when finished
  volume: 1.0,                // Volume 0.0 to 1.0
  playbackRate: 1.0,          // Playback speed
  position: 0,                // Start time in seconds
  spatial: false,             // default false: same volume everywhere
  spatialMinDistance: 0,      // default 0
  spatialMaxDistance: 60      // default 60
})
```

`src` for live video: an HLS URL (`https://example.com/stream.m3u8`), or `livekit-video://current-stream` for the scene's stream key, DCL Cast or a Cast presentation. To know whether that stream is live and from what source, use `@dcl/sdk/cast` (`cast-and-admin-screens.md`).

### Video Texture Setup

```typescript
import { engine, Transform, VideoPlayer, Material, MeshRenderer } from '@dcl/sdk/ecs'
import { Color3, Vector3 } from '@dcl/sdk/math'

const screen = engine.addEntity()
Transform.create(screen, {
  position: Vector3.create(8, 3, 15.9),
  scale: Vector3.create(8, 4.5, 1), // 16:9 ratio
})
MeshRenderer.setPlane(screen)
VideoPlayer.create(screen, { src: 'https://example.com/video.mp4', playing: true, loop: true })

const videoTexture = Material.Texture.Video({ videoPlayerEntity: screen })

// Basic material (best performance)
Material.setBasicMaterial(screen, { texture: videoTexture })

// OR a PBR material with emissive (brighter, self-lit screen)
Material.setPbrMaterial(screen, {
  texture: videoTexture,
  roughness: 1.0,
  specularIntensity: 0,
  metallic: 0,
  emissiveTexture: videoTexture,
  emissiveIntensity: 0.6,
  emissiveColor: Color3.White()
})
```

A second screen showing the same video needs only a mesh and a material with the same `videoTexture`, no `VideoPlayer`.

### Video on glTF Model

`GltfNodeModifiers` swaps the material of a GLTF model for a video texture (`path: ''` = the whole model):

```typescript
VideoPlayer.create(myEntity, { src: 'https://example.com/stream.m3u8', playing: true })

GltfNodeModifiers.create(myEntity, {
  modifiers: [
    {
      path: '',
      material: {
        material: {
          $case: 'pbr',
          pbr: { texture: Material.Texture.Video({ videoPlayerEntity: myEntity }) },
        },
      },
    },
  ],
})
```

### Video Events

```typescript
import { videoEventsSystem, VideoState } from '@dcl/sdk/ecs'

videoEventsSystem.registerVideoEventsEntity(entity, (event) => {
  if (event.state === VideoState.VS_ERROR) console.log('video failed')
  console.log('Time:', event.currentOffset, 'of', event.videoLength) // seconds
})

videoEventsSystem.getVideoState(entity)          // latest PBVideoEvent | undefined, without a callback
videoEventsSystem.hasVideoEventsEntity(entity)   // boolean
videoEventsSystem.removeVideoEventsEntity(entity)
```

**VideoState values:** `VS_NONE`, `VS_ERROR`, `VS_LOADING`, `VS_READY`, `VS_PLAYING`, `VS_BUFFERING`, `VS_SEEKING`, `VS_PAUSED`.

**Re-registration preserves the last-reported state:** calling `registerVideoEventsEntity` on an already-registered entity replaces the callback, and the new one does not replay a state change already reported. The same holds for `assetLoadLoadingStateSystem.registerAssetLoadLoadingStateEntity`: re-registering keeps the count of already-reported events.

### Confirm the preview loop limitation

For a scene-local video that does not loop in local preview (`SKILL.md` → *VideoPlayer*): take the file's `hash` from `GET /content/entities/scene?pointer=<x,y>` on the preview server, then request `/content/contents/<hash>` with `Range: bytes=0-127`. The preview route ignores `Range` and returns the whole file with `200`; `200` instead of `206` is this limitation. Deployed scenes' content servers answer ranges with `206`.
