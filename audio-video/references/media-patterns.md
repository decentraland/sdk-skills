# Audio & Video Patterns

Recipes for media that every client keeps in step from the clock, with no networking.

## Shared radio station

Build the station from per-track files with known durations. Every client builds the same playlist from the clock, so all players hear the same track. Only the track is shared: `AudioStream` cannot seek, so a late joiner hears the current track from its start and is cut at its scheduled end.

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

## Scheduled video and show control

A venue that plays a schedule (recordings at fixed times, live streams, an intermission loop) with no server, and the rules for any seek or `src` switch.

- **A scheduled recording needs no networking.** Each client starts it at `position = Date.now() / 1000 - startEpoch`, modulo the video length when it loops (keep the length in your schedule data: the client learns it only after loading). Late joiners land in the right place; accuracy is each device's clock.
- **Write no `position` for a live stream:** the Unity Explorer skips the seek for live media and starts at the live edge.
- **Switch `src` with a seek in two steps:** `playing: false` now, then on a later tick `src`, `position`, `loop` and `playing: true` in one write. The Unity Explorer re-creates the player on a `src` change and applies `position` once the new media opens; Bevy not checked.
- **Clear `position` once the video is playing.** The Unity Explorer re-applies a set `position` on every later `playing` flip, so pausing and resuming a video joined mid-way jumps back to the join point. Write `position: undefined` after the seek has landed.
- **Right after a seek, `currentOffset` still reads the old time.** Gate anything driven by video time until `getVideoState(e)?.state === VideoState.VS_PLAYING` and `currentOffset` is within ~2 s of the target, with a cap of a few seconds so a live stream or a failed seek cannot block forever.
- **Drive show control from `currentOffset`, not a separate timer.** Cues keyed on video time follow buffering, pauses and seeks.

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
- Unity sends a `VideoEvent` whenever the playback time changes, so `getVideoState(e).currentOffset` advances frame by frame while playing; register a callback with `registerVideoEventsEntity` only for state changes.
