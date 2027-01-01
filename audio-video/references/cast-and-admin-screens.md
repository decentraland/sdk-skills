# DCL Cast module and Admin Tools screens

## The `@dcl/sdk/cast` module

`@dcl/sdk` 7.35.1+. In local preview the state is always `'unavailable'`: test in the deployed scene.

- `openCast(role)`, `role: 'viewer' | 'admin' | 'owner'` (table below).
- `cast.show(screen, fit = true)` writes only `VideoPlayer.src = 'livekit-video://current-stream'` on the entity (creating the `VideoPlayer` when missing) and, while the aspect ratio is known, fits `Transform.scale` x/y to the picture inside the size the entity has at that call. The plane mesh and `Material.Texture.Video` are yours to set up.
- `cast.onChange(fn)` returns an unsubscribe function and fires when something showable changes, not on every poll. `cast.state` reads the current value.
- `cast.close()` clears the source, restores fitted sizes and stops the polling system.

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

**Screen shape**: `ratio(s)` takes a `'following'` state (narrow `s.tag` first) and returns width ÷ height of the slide while a presentation shows, else of the stream where the explorer reports its size (Unity does, the web Explorer does not), else `0`. `contain([w, h], ratio)` returns the largest `[w, h]` of that ratio inside the box. `show(screen, false)` leaves the scale alone; calling it on a fitted screen restores its original size. `show()` also writes `src` (the stream once the handle follows, `''` on `close()`), so on a screen Admin Tools drives, where an admin may pick a URL instead, set `Transform.scale` x/y to `contain(originalBox, ratio(s))` yourself in `onChange`.

## Admin Tools video screen

A Video Screen listed in Admin Tools `videoControl.videoPlayers` (**script-components** → smart-items.md → Admin Tools).

- It plays `defaultURL` until an admin sets a URL, **DCL Cast → Activate room**, or a stream key.
- Stream-key and DCL Cast requests are refused in local preview ("LocalPreview not supported"): test streaming only in the deployed scene.
- **Restart** pauses at `position: -1`, then plays from 0 after ≥ 200 ms, on every client; pause, volume and resume keep an authored `VideoPlayer.position`. It needs the scene built with `@dcl/asset-packs` 2.30.3+; a scene built earlier keeps the old Restart until it is rebuilt and redeployed.
- `@dcl/sdk` 7.36.0 ships `@dcl/asset-packs` 3.1.0, whose video panel reads the stream key, the Cast links and the presentation through `@dcl/sdk/cast`, and starts each screen from its `defaultURL`, never from the screen component a visitor can write.
- Admin Tools re-applies its state only when the screen's `src` differs from what the admin last set, so a scene-code write to `playing` with the same `src` stays until the next admin action [UNVERIFIED at runtime].
