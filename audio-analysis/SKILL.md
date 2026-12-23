---
name: audio-analysis
description: Read real-time amplitude and 8-band frequency data from any AudioSource, AudioStream, or VideoPlayer entity in a Decentraland SDK7 scene with the AudioAnalysis component. Use when the user asks for music visualizers, beat reactivity, equalizers, or audio-reactive scenes. To play sound see audio-video.
---

# AudioAnalysis

Real-time audio signal analysis attached to any entity that already has an `AudioSource`, `AudioStream`, or `VideoPlayer`. The renderer analyzes the audio frame buffer and writes results back into the component each tick; scenes read them to drive visualizers, beat-reactive geometry, lights, etc.

## RULE: Requires an audio-emitting component on the same entity

The entity MUST also have an `AudioSource`, `AudioStream`, or `VideoPlayer` (progressive MP4/WebM files and HLS `.m3u8` streams both work). `AudioAnalysis` alone produces no data. There is no global mix-down: each source you want to react to needs its own `AudioAnalysis`.

## RULE: Audio must be playing for non-zero output

If the source is paused, muted, or not yet loaded, `amplitude` and all `bands[]` stay at `0`. There is no "ready" event: start your reactive systems unconditionally.

## RULE: Not implemented everywhere, so always design a silent fallback

- **Unity (desktop):** implemented.
- **Mobile (Godot):** `AudioSource` only. `AudioStream` and `VideoPlayer` read `0`. Band values differ from desktop by a constant factor (and band edges differ, since mobile downmixes to mono first), so tune thresholds and gains on both clients.
- **Bevy:** ignores the component (no analysis written).

Where it is unimplemented the values stay at `0`, the same as silence: no error, the scene just goes still. Design a fallback that does not depend on `amplitude` (e.g. a base scale, a looping tween) so the scene still reads on every client.

## RULE: Use `createAudioAnalysis`, not `create`

`AudioAnalysis.createAudioAnalysis(entity, mode?, amplitudeGain?, bandsGain?)` pre-fills all required fields; the raw `AudioAnalysis.create(entity, {...})` makes you provide every band and amplitude field. `createOrReplaceAudioAnalysis` overwrites an existing one without throwing.

| Parameter | Default | Notes |
| --- | --- | --- |
| `mode` | `PBAudioAnalysisMode.MODE_LOGARITHMIC` (`1`) | Gain-scaled, log-mapped and clamped to `0..1`; use it for visualizers. At default gains, typical music sits around `0..0.5`. |
| | `PBAudioAnalysisMode.MODE_RAW` (`0`) | The same bands as unscaled mean FFT magnitudes: unbounded, and they scale with the audio buffer length. Gains are ignored. Only for doing your own normalization. |
| `amplitudeGain` | `5.0` | Multiplies `amplitude`. Only used in `MODE_LOGARITHMIC`. |
| `bandsGain` | `0.05` | Multiplies all 8 bands. Only used in `MODE_LOGARITHMIC`. |

Both helpers turn `MODE_RAW` into `MODE_LOGARITHMIC` (it is `0`, and they test `mode ||`). For raw values, set it after creating: `AudioAnalysis.getMutable(entity).mode = PBAudioAnalysisMode.MODE_RAW`.

## RULE: Read via `readIntoView` into a pre-allocated view

Allocate the `AudioAnalysisView` (a type exported from `@dcl/sdk/ecs`) once and reuse it every frame; do not create it inside the system. The `bands` array MUST be pre-sized to 8: `bands[0]` = lowest frequency (sub-bass), `bands[7]` = highest (treble/air). `amplitude` is the overall signal strength of the current audio frame. On the component itself the bands are the fields `band0` to `band7`.

```typescript
import { AudioAnalysis, AudioAnalysisView, engine, Transform } from "@dcl/sdk/ecs";
import { Vector3 } from "@dcl/sdk/math";

AudioAnalysis.createAudioAnalysis(audioEntity); // same entity as the AudioSource / AudioStream / VideoPlayer

const view: AudioAnalysisView = { amplitude: 0, bands: new Array<number>(8) };

engine.addSystem(() => {
  AudioAnalysis.readIntoView(audioEntity, view); // throws if the entity has no AudioAnalysis

  // Pulse an entity's scale to overall amplitude
  const s = 1 + view.amplitude * 10; // base 1, gain to taste
  Transform.getMutable(pulseEntity).scale = Vector3.create(s, s, s);

  // Bass-only kick: react to the lowest bands
  const bass = view.bands[0] + view.bands[1]; // sub + low
  if (bass > 0.7) {
    /* trigger flash */
  }
});
```

`tryReadIntoView(entity, out): boolean` returns `false` instead of throwing when the component is missing; use it when the analysis may be attached later.

Beat-driven flashes and sky or light changes fall under **lighting-environment** → *RULE: Photosensitivity* (≤ 3 flashes/s, and a toggle for a music-reactive show).

For a complete music visualizer (amplitude sphere + 8-bar equalizer), plus light, particle, color and smoothing variations, see `{baseDir}/references/audio-analysis-example.md`.

## Gotchas

- **Throttled updates.** The renderer runs analysis under a frame-time budget: values can skip frames under heavy load. Interpolate with `dt` rather than assuming a fixed update cadence.
- **Desktop band model:**
  - Each update analyses the latest audio buffer only (1024 frames ≈ 21 ms at 48 kHz): no window, no averaging over time, no smoothing. Values jitter frame to frame; smooth them yourself.
  - Band `i` is the mean FFT magnitude between fixed edges 0, 60, 120, 250, 500, 1000, 2000, 4000 Hz and Nyquist; `amplitude` is the buffer's RMS. `MODE_LOGARITHMIC` returns `min(1, log10(x × gain + 1))`.
  - Stereo output is analysed as one interleaved signal, so for ordinary stereo music each frequency lands at about half its value: in practice ~0–120, 120–240, 240–500, 500–1000 Hz, 1–2, 2–4, 4–8 kHz and 8 kHz+. [UNVERIFIED: derived from source and a numeric model, not measured in-world]
- **Tune thresholds as a ratio to a running average of the same band**, never as absolute values from an offline simulation (tried in-world, those never fired).
- **To mark a moment in a stream** (a song start), prepend a short pattern of alternating tones that fall in two different bands and detect each band against its own on/off contrast; this needs no knowledge of band edges or gains, and worked on a live stream with live guitar over it.
- **`AudioSource.pitch` shifts the bands.** The analysis runs on the audio as played, so a higher pitch moves band energy upward.

No scene permission or hostname whitelist is needed: `ALLOW_MEDIA_HOSTNAMES` / `allowedMediaHostnames` are legacy and ignored (`{baseDir}/../create-scene/references/scene-json.md` → Required Permissions).

## Example scenes

- [audio-visualization](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-10-audio-visualization): three independent visualizer groups, one each for an `AudioSource`, a `VideoPlayer` on an MP4 and a `VideoPlayer` on an HLS `.m3u8` stream; each amplitude sphere is also its source's play/pause button.
